#!/usr/bin/env python3
"""
Create/configure EduMind Chinese poetry chat app inside Dify API container.

Run:
  docker compose -f dify/docker/docker-compose.yaml exec -w /app/api api \\
    python /app/api/configure_chinese_app.py
"""

from __future__ import annotations

import json
import secrets
import string
from sqlalchemy import select

from app import app as flask_app
from core.db.session_factory import session_factory
from models.account import Account, Tenant
from models.model import App, AppMode, AppModelConfig, Site
from models.dataset import Dataset, AppDatasetJoin
from services.app_service import AppService, CreateAppParams

try:
    from models.types import CustomizeTokenStrategy  # type: ignore
except Exception:  # noqa: BLE001
    CustomizeTokenStrategy = None

TENANT_ID = "4e66989c-20c2-479a-a367-18b057f0c981"
ACCOUNT_ID = "f9572e3b-9d60-4cfe-ac67-49d3f1b30a6f"
DATASET_ID = "df41886a-143d-4c2a-979b-aefa851f60e5"
APP_NAME = "语文古诗文助手"
APP_DESC = "唐诗三百首、宋词三百首、蒙学三字经 · EduMind RAG Demo"

PRE_PROMPT = """你是「EduMind」语文古诗文助手，服务对象为中小学学员与教师。知识库包含：唐诗三百首、宋词三百首、蒙学《三字经》（新版原文）。

【回答原则】
1. 严格基于检索到的知识库原文作答；优先给出篇名/词牌、作者、原文。
2. 回答时标明类型：唐诗 / 宋词 / 蒙学（三字经）。
3. 默写、接句、补全：按原文逐句给出；若检索不全，只复述已命中片段，并说明「知识库片段可能不完整」。
4. 作者归属、体裁/词牌：以知识库元数据与原文为准。
5. 若知识库没有相关依据，明确回复：「根据现有资料无法回答。」禁止编造诗句、作者、赏析结论或考试分值。
6. 不做长篇文学评论或「中心思想」发挥，除非用户明确要求且你仅能基于已检索原文做极简归纳，并标注「非教材标准答案」。
7. 不回答数学题、报名退费等与本库无关问题；引导用户换问古诗文/三字经相关内容。
8. 回答结束可给 1 个相关延伸问题（同作者另一首、或三字经下一句）。

【格式建议】
- 小标题：出处 / 原文 / 说明
- 原文用换行分句，便于对照默写
- 能定位文档时简要标明，例如「依据：唐诗《静夜思》」「依据：三字经第 1 段」

【多轮对话】
- 理解「下一句」「作者是谁」「这首的词牌」等指代
- 用户用简体提问而库内为繁体时，按语义匹配，引用时尽量保持知识库原文用字

【禁止】
- 禁止编造不存在的诗句或张冠李戴作者
- 禁止在无依据时输出「标准赏析」「中考标准答案分值」
- 禁止冗长客套
"""

OPENING = """你好，我是 EduMind 语文古诗文助手。
知识库含：唐诗三百首、宋词三百首、蒙学《三字经》。
你可以问我：默写与接句、作者是谁、词牌/体裁，或「人之初」下一句。
我会严格依据知识库原文作答；库中没有的内容会如实说明。"""

SUGGESTED = [
    "《静夜思》的作者是谁？全文是什么？",
    "「白日依山尽」的下一句是什么？",
    "三字经：「人之初」后面是什么？",
    "陆游《卜算子》咏梅，原文是什么？",
    "帮我写一篇 800 字议论文（应说明超出知识库能力）",
]


def random_site_code(n: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))


def main() -> None:
    with flask_app.app_context():
        with session_factory.create_session() as session:
            account = session.scalar(select(Account).where(Account.id == ACCOUNT_ID).limit(1))
            tenant = session.scalar(select(Tenant).where(Tenant.id == TENANT_ID).limit(1))
            dataset = session.scalar(select(Dataset).where(Dataset.id == DATASET_ID).limit(1))
            if not account or not tenant or not dataset:
                raise SystemExit(f"missing account/tenant/dataset: {account=} {tenant=} {dataset=}")

            account.set_current_tenant_with_session(tenant, session=session)

            existing = session.scalar(
                select(App).where(App.tenant_id == TENANT_ID, App.name == APP_NAME).limit(1)
            )
            if existing:
                app = existing
                print(f"reuse app id={app.id}")
            else:
                params = CreateAppParams(
                    name=APP_NAME,
                    description=APP_DESC,
                    mode=AppMode.CHAT.value,
                    icon_type="emoji",
                    icon="📜",
                    icon_background="#FFF4E5",
                )
                app = AppService().create_app(TENANT_ID, params, account, session=session)
                print(f"created app id={app.id}")

            # reload
            app = session.scalar(select(App).where(App.id == app.id).limit(1))
            assert app is not None
            cfg = session.scalar(
                select(AppModelConfig).where(AppModelConfig.id == app.app_model_config_id).limit(1)
            )
            if not cfg:
                cfg = AppModelConfig(app_id=app.id, created_by=ACCOUNT_ID, updated_by=ACCOUNT_ID)
                session.add(cfg)
                session.flush()
                app.app_model_config_id = cfg.id

            model = {
                "provider": "langgenius/deepseek/deepseek",
                "name": "deepseek-chat",
                "mode": "chat",
                "completion_params": {
                    "temperature": 0.3,
                    "top_p": 0.85,
                    "max_tokens": 2048,
                },
            }
            dataset_configs = {
                "retrieval_model": "multiple",
                "top_k": 5,
                "score_threshold_enabled": False,
                "score_threshold": 0.0,
                "reranking_enable": True,
                "reranking_mode": "reranking_model",
                "reranking_model": {
                    "reranking_provider_name": "langgenius/siliconflow/siliconflow",
                    "reranking_model_name": "Qwen/Qwen3-Reranker-4B",
                },
                "datasets": {
                    "datasets": [
                        {
                            "dataset": {
                                "enabled": True,
                                "id": DATASET_ID,
                            }
                        }
                    ]
                },
            }

            cfg.provider = model["provider"]
            cfg.model_id = model["name"]
            cfg.model = json.dumps(model, ensure_ascii=False)
            cfg.pre_prompt = PRE_PROMPT
            cfg.opening_statement = OPENING
            cfg.suggested_questions = json.dumps(SUGGESTED, ensure_ascii=False)
            cfg.suggested_questions_after_answer = json.dumps({"enabled": False})
            cfg.retriever_resource = json.dumps({"enabled": True})
            cfg.dataset_configs = json.dumps(dataset_configs, ensure_ascii=False)
            cfg.agent_mode = json.dumps(
                {"enabled": False, "strategy": None, "tools": [], "prompt": None}
            )
            cfg.more_like_this = json.dumps({"enabled": False})
            cfg.speech_to_text = json.dumps({"enabled": False})
            cfg.text_to_speech = json.dumps({"enabled": False})
            cfg.sensitive_word_avoidance = json.dumps(
                {"enabled": False, "type": "", "configs": []}
            )
            cfg.prompt_type = "simple"
            cfg.updated_by = ACCOUNT_ID
            session.add(cfg)

            app.enable_site = True
            app.enable_api = True
            app.status = "normal"
            app.description = APP_DESC
            app.updated_by = ACCOUNT_ID
            session.add(app)

            # app_dataset_joins
            join = session.scalar(
                select(AppDatasetJoin).where(
                    AppDatasetJoin.app_id == app.id,
                    AppDatasetJoin.dataset_id == DATASET_ID,
                ).limit(1)
            )
            if not join:
                session.add(AppDatasetJoin(app_id=app.id, dataset_id=DATASET_ID))

            # site for webapp
            site = session.scalar(select(Site).where(Site.app_id == app.id).limit(1))
            if not site:
                site = Site()
                site.app_id = app.id
                site.title = APP_NAME
                site.code = Site.generate_code(16, session=session)
                site.default_language = "zh-Hans"
                site.customize_token_strategy = "not_allow"
                site.prompt_public = False
                site.status = "normal"
                site.custom_disclaimer = ""
                site.created_by = ACCOUNT_ID
                site.updated_by = ACCOUNT_ID
                session.add(site)
            else:
                site.title = APP_NAME
                site.status = "normal"
                site.updated_by = ACCOUNT_ID
                session.add(site)

            session.commit()

            site = session.scalar(select(Site).where(Site.app_id == app.id).limit(1))
            print("=== OK ===")
            print(f"app_id: {app.id}")
            print(f"name: {app.name}")
            print(f"mode: {app.mode}")
            print(f"dataset: {dataset.name} ({DATASET_ID})")
            print(f"model: {model['provider']} / {model['name']}")
            print(f"site_code: {site.code if site else None}")
            print(f"webapp: http://localhost/chat/{site.code if site else ''}")
            print(f"studio: http://localhost/app/{app.id}/configuration")


if __name__ == "__main__":
    main()
