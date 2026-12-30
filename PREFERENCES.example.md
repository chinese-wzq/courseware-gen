# 用户偏好（模板）

把本文件复制成技能根的 `PREFERENCES.md` 后按需修改。`PREFERENCES.md` 已在 `.gitignore` 里，不会入库。

`SKILL.md` 与 `references/` 不写死模型和个人偏好；没有 `PREFERENCES.md` 时，agent 按 `SKILL.md` 的默认推荐执行，并在动手前问用户一次。

## 视觉转录子代理的模型

- 派发读图子代理时显式指定的模型：`deepseek-v4.1-flash`（经济型多模态）
- 换模型时改这一行；模型不可用时 agent 应停止派发并报告，不自动切换

## 课堂实录的 ASR

- 引擎：`FireRedASR2-AED`（`FireRedTeam/FireRedASR2S`，Apache-2.0），用技能内的 `scripts/transcribe.sh`
- 显存档位：`ASR_HALF=0`（≥8GB 显存实测可跑）；<8GB 先试 `ASR_HALF=1`，OOM 再降 batch 或退 CPU
- 语种识别：`ENABLE_LID=0`（中文课跳过，省下语种识别模型的下载）
- 整段一次跑完，禁止切段；中断后从头重跑

## 教案编写的分工

- 每节课单独派一个子代理写稿，主代理只派发与验收：`是`
- 子代理类型：`general-purpose`

## 课件审计的分工

- 每份课件单独派一个子代理审计并完善，主代理只派发与验收：`是`
- 派发方式：`create_chat_session`（新建独立会话，带回 `callbackMode="supervise"`），不用 Agent 工具
- 审计子代理的模型：`deepseek-v4.1-flash`（经济型 Flash；换模型时改这一行，多份课件并行派发）
- 模型不可用时停止派发并报告，不自动切换
- 审计结论只在对话里给，不写报告文件

## 其他

- 交付前质检：`check.py` 必须 `FAIL 0`；`smoke_test.py` 有 playwright 时顺手跑一次
