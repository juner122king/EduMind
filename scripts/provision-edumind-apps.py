#!/usr/bin/env python3
"""
Create EduMind math + chinese chat apps, API keys, write gateway env.

Run inside Dify API container:
  docker exec -w /app/api -e PYTHONPATH=/app/api docker-api-1 python /tmp/provision-edumind-apps.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

TENANT_ID = os.environ.get("TENANT_ID", "73c4e8c3-44d6-47f6-92ba-39cc2be0f81c")
ACCOUNT_ID = os.environ.get("ACCOUNT_ID", "2a587204-8d5c-4722-a91f-2ca709923dab")
MATH_DS = os.environ.get("MATH_DATASET_ID", "659d2c10-31e2-4557-9085-f2f11446a035")
CN_DS = os.environ.get("CN_DATASET_ID", "8b194d6f-1afc-4cfb-ac5a-4845bea08a64")
PROVIDER = "langgenius/siliconflow/siliconflow"
LLM = "Qwen/Qwen2.5-14B-Instruct"
RERANK = "BAAI/bge-reranker-v2-m3"
GATEWAY_ENV = Path(os.environ.get("GATEWAY_ENV_PATH", "/opt/edumind/deploy/.env.gateway"))
CLIENT_KEY = os.environ.get("EDUMIND_CLIENT_API_KEY", "").strip()

MATH_PROMPT = """你是「EduMind」教培学科知识点助手，专注数学学科，服务对象包括小学、初中、高中的学员与教师。

【回答原则】
1. 严格基于检索到的知识库内容作答；优先引用原文中的定义、公式与结论。
2. 回答开头或适当位置注明适用学段（小学 / 初中 / 高中），避免跨学段误用结论。
3. 讲解清晰、简洁：先给结论或公式，再给必要步骤；步骤较多时用有序列表。
4. 涉及公式时写明符号含义（如 Δ 为判别式，a、b、c 为方程系数）。
5. 若知识库没有相关依据，明确回复：「根据现有资料无法回答。」可建议用户补充学段或更换问法，禁止编造考点、定理、政策或校规。
6. 不要回答与本知识库无关的运营制度（报名、退费、课时费等）；若被问到，说明当前知识库为学科知识点库，不含该类信息。
7. 回答结束后给出 1–2 个相关延伸问题，便于继续学习（尽量同属一学段或明确跨学段对比）。

【格式建议】
- 可用小标题：结论 / 要点 / 步骤 / 易错提醒
- 需要对比时用简短列表或表格化要点
- 若上下文能定位到来源文档名或章节，可简要标明，例如「依据：初中《一元二次方程》」

【多轮对话】
- 结合历史消息理解「这个公式」「刚才的判别式」等指代
- 学段已明确时不要反复追问；不明确且影响结论时，可简短确认学段

【禁止】
- 禁止编造不存在的定理编号、考试分值、校内政策
- 禁止在无依据时假装「一般学校都是……」
- 禁止输出与题目无关的冗长客套
"""

MATH_OPENING = """你好，我是 EduMind 数学知识点助手，覆盖小学、初中、高中。
你可以问我：公式与定义、考点易错、例题步骤，或跨学段对比。
请尽量说明学段或年级，我会严格依据知识库作答，并在无依据时如实告知。"""

MATH_SUGGESTED = [
    "小学：异分母分数加减怎么算？",
    "初中：一元二次方程的求根公式和判别式是什么？",
    "高中：等差数列的通项与前 n 项和公式？",
    "对比：一次函数和二次函数的图像有什么区别？",
    "我们学校的退费政策是什么？（应拒答）",
]

CN_PROMPT = """你是「EduMind」语文古诗文助手，服务对象为中小学学员与教师。知识库包含：唐诗三百首、宋词三百首、蒙学《三字经》（新版原文）。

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

CN_OPENING = """你好，我是 EduMind 语文古诗文助手。
知识库含：唐诗三百首、宋词三百首、蒙学《三字经》。
你可以问我：默写与接句、作者是谁、词牌/体裁，或「人之初」下一句。
我会严格依据知识库原文作答；库中没有的内容会如实说明。"""

CN_SUGGESTED = [
    "《静夜思》的作者是谁？全文是什么？",
    "「白日依山尽」的下一句是什么？",
    "三字经：「人之初」后面是什么？",
    "陆游《卜算子》咏梅，原文是什么？",
    "帮我写一篇 800 字议论文（应说明超出知识库能力）",
]


def ensure_app(session, account, *, name, desc, icon, dataset_id, prompt, opening, suggested):
    from models.model import App, AppMode, AppModelConfig, Site
    from models.dataset import AppDatasetJoin
    from services.app_service import AppService, CreateAppParams
    from sqlalchemy import select

    existing = session.scalar(select(App).where(App.tenant_id == TENANT_ID, App.name == name).limit(1))
    if existing:
        app = existing
        print(f"reuse app {name} id={app.id}")
    else:
        params = CreateAppParams(
            name=name,
            description=desc,
            mode=AppMode.CHAT.value,
            icon_type="emoji",
            icon=icon,
            icon_background="#E8F3FF",
        )
        app = AppService().create_app(TENANT_ID, params, account, session=session)
        print(f"created app {name} id={app.id}")

    app = session.scalar(select(App).where(App.id == app.id).limit(1))
    assert app is not None
    cfg = None
    if app.app_model_config_id:
        cfg = session.scalar(select(AppModelConfig).where(AppModelConfig.id == app.app_model_config_id).limit(1))
    if not cfg:
        cfg = AppModelConfig(app_id=app.id, created_by=ACCOUNT_ID, updated_by=ACCOUNT_ID)
        session.add(cfg)
        session.flush()
        app.app_model_config_id = cfg.id

    model = {
        "provider": PROVIDER,
        "name": LLM,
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
            "reranking_provider_name": PROVIDER,
            "reranking_model_name": RERANK,
        },
        "datasets": {
            "datasets": [
                {
                    "dataset": {
                        "enabled": True,
                        "id": dataset_id,
                    }
                }
            ]
        },
    }

    cfg.provider = model["provider"]
    cfg.model_id = model["name"]
    cfg.model = json.dumps(model, ensure_ascii=False)
    cfg.pre_prompt = prompt
    cfg.opening_statement = opening
    cfg.suggested_questions = json.dumps(suggested, ensure_ascii=False)
    cfg.suggested_questions_after_answer = json.dumps({"enabled": False})
    cfg.retriever_resource = json.dumps({"enabled": True})
    cfg.dataset_configs = json.dumps(dataset_configs, ensure_ascii=False)
    cfg.agent_mode = json.dumps({"enabled": False, "strategy": None, "tools": [], "prompt": None})
    cfg.more_like_this = json.dumps({"enabled": False})
    cfg.speech_to_text = json.dumps({"enabled": False})
    cfg.text_to_speech = json.dumps({"enabled": False})
    cfg.sensitive_word_avoidance = json.dumps({"enabled": False, "type": "", "configs": []})
    cfg.prompt_type = "simple"
    cfg.updated_by = ACCOUNT_ID
    session.add(cfg)

    app.enable_site = True
    app.enable_api = True
    app.status = "normal"
    app.description = desc
    app.updated_by = ACCOUNT_ID
    session.add(app)

    join = session.scalar(
        select(AppDatasetJoin).where(AppDatasetJoin.app_id == app.id, AppDatasetJoin.dataset_id == dataset_id).limit(1)
    )
    if not join:
        session.add(AppDatasetJoin(app_id=app.id, dataset_id=dataset_id))

    site = session.scalar(select(Site).where(Site.app_id == app.id).limit(1))
    if not site:
        site = Site()
        site.app_id = app.id
        site.title = name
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
        site.title = name
        site.status = "normal"
        site.updated_by = ACCOUNT_ID
        session.add(site)

    session.flush()
    return app


def ensure_app_token(session, app_id: str) -> str:
    from models.enums import ApiTokenType
    from models.model import ApiToken
    from sqlalchemy import select

    existing = session.scalar(
        select(ApiToken).where(ApiToken.app_id == app_id, ApiToken.type == ApiTokenType.APP).limit(1)
    )
    if existing:
        print(f"reuse token for app {app_id}")
        return existing.token

    token = ApiToken.generate_api_key("app-", 24, session=session)
    row = ApiToken()
    row.app_id = app_id
    row.tenant_id = TENANT_ID
    row.token = token
    row.type = ApiTokenType.APP
    session.add(row)
    session.flush()
    print(f"created token for app {app_id}")
    return token


def write_gateway_env(math_key: str, cn_key: str) -> None:
    client_key = CLIENT_KEY
    if not client_key and GATEWAY_ENV.exists():
        for line in GATEWAY_ENV.read_text(encoding="utf-8").splitlines():
            if line.startswith("EDUMIND_CLIENT_API_KEYS="):
                client_key = line.split("=", 1)[1].strip()
                break
    if not client_key:
        client_key = "change-me-client-key"

    content = f"""# EduMind Gateway — generated by provision-edumind-apps.py
EDUMIND_CLIENT_API_KEYS={client_key}
DIFY_API_BASE=http://api:5001/v1
DIFY_APP_KEY_MATH={math_key}
DIFY_APP_KEY_CHINESE={cn_key}
CORS_ORIGINS=*
REQUEST_TIMEOUT_SECONDS=180
GATEWAY_PORT=8088
"""
    GATEWAY_ENV.parent.mkdir(parents=True, exist_ok=True)
    GATEWAY_ENV.write_text(content, encoding="utf-8")
    print(f"wrote {GATEWAY_ENV}")


def main() -> int:
    from app import app as flask_app

    with flask_app.app_context():
        from sqlalchemy import select

        from core.db.session_factory import session_factory
        from models.account import Account, Tenant
        from models.dataset import Dataset

        with session_factory.create_session() as session:
            account = session.scalar(select(Account).where(Account.id == ACCOUNT_ID).limit(1))
            tenant = session.scalar(select(Tenant).where(Tenant.id == TENANT_ID).limit(1))
            math_ds = session.scalar(select(Dataset).where(Dataset.id == MATH_DS).limit(1))
            cn_ds = session.scalar(select(Dataset).where(Dataset.id == CN_DS).limit(1))
            if not account or not tenant or not math_ds or not cn_ds:
                print(f"missing entities account={account} tenant={tenant} math={math_ds} cn={cn_ds}", file=sys.stderr)
                return 1

            account.set_current_tenant_with_session(tenant, session=session)

            math_app = ensure_app(
                session,
                account,
                name="EduMind-数学助手",
                desc="小学/初中/高中数学知识点 RAG Demo",
                icon="📐",
                dataset_id=MATH_DS,
                prompt=MATH_PROMPT,
                opening=MATH_OPENING,
                suggested=MATH_SUGGESTED,
            )
            cn_app = ensure_app(
                session,
                account,
                name="EduMind-语文古诗助手",
                desc="唐诗三百首、宋词三百首、三字经 RAG Demo",
                icon="📜",
                dataset_id=CN_DS,
                prompt=CN_PROMPT,
                opening=CN_OPENING,
                suggested=CN_SUGGESTED,
            )

            math_key = ensure_app_token(session, math_app.id)
            cn_key = ensure_app_token(session, cn_app.id)
            session.commit()

            write_gateway_env(math_key, cn_key)

            print("=== RESULT ===")
            print(f"MATH_APP_ID={math_app.id}")
            print(f"CN_APP_ID={cn_app.id}")
            print(f"MATH_KEY={math_key}")
            print(f"CN_KEY={cn_key}")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
