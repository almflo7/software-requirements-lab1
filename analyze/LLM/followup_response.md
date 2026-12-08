## 1. 制作后取消与配送任务状态：任务查询存在真实缺陷

**需求依据。** REQ-009（`requirements.md` 第 106、108–110 行）要求批准取消后停止配送、订单显示已取消；REQ-016（第 190 行）要求订单取消后，配送人员只能看到必要的脱敏信息。

**触发条件与路径。** 已付款订单进入 `awaiting_pickup`，配送任务已分配给配送员且 `delivery_tasks.status='accepted'`。顾客申请取消后，商家批准：

1. [app/after_sales.py (line 163)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/after_sales.py:163) 的 `decide_cancellation` 将申请记为 `approved`，并在第 169–171 行将订单改为 `cancelled`、发起退款；它没有更新配送任务。
2. 配送员调用 [app/ui/data.py (line 197)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/ui/data.py:197) 的 `UiData.tasks()`。第 202–205 行按 `courier_id` 查询任务，仍返回这笔已取消订单，且包含未经脱敏的 `phone_snapshot`、`address_snapshot`。这是**任务查询结果**中的具体错误。
3. [app/ui/courier.py (line 27)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/ui/courier.py:27) 第 30–31 行会在绘制任务页面前过滤已取消订单；因此不能声称该页面显示了上述原始信息。[app/access.py (line 44)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/access.py:44) 的 `view_order` 也会对已取消订单脱敏。
4. 派单会因订单状态被 [app/delivery.py (line 39)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/delivery.py:39) 第 39–43 行拒绝；配送员接单和确认取餐分别在第 109–110、173–175 行核对订单状态，也会被拒绝。

**判断。** `delivery_tasks.status` 留在 `accepted` 本身未构成“取消后仍能配送”的反例；实际操作和任务页面都按订单状态拦截。但 `UiData.tasks()` 将已取消订单的完整电话和地址返回给配送员，直接违反 REQ-016 的查询范围。源码已足以确定该返回结果，无需依赖运行或未提供的服务。

## 2. 支付及退款结果注入权限：原疑点按角色越权判断为误报

**需求依据。** REQ-001（`requirements.md` 第 10–11 行）要求按角色限制操作；REQ-006 第 70–74 行、REQ-010 第 118–122 行要求处理模拟支付和退款结果。需求**没有规定模拟结果必须由哪一角色注入**，也没有定义回调的认证凭据。

**入口与校验路径。**

- CLI 的 `payment-result`、`refund-result` 入口位于 [app/cli.py (line 353)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/cli.py:353)：第 358–360 行要求有效会话，第 380–389 行要求会话账号是管理员，随后第 427–430、453–456 行才调用两个结果函数。顾客、商家、配送员从这两个 CLI 命令注入结果会被拒绝。
- 顾客界面的“模拟付款”在 [app/ui/customer.py (line 361)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/ui/customer.py:361) 第 361–370 行调用 `start_payment`，随后对该请求调用 `apply_payment_result(..., True)`。这是顾客为**本人待付款订单**执行需求允许的付款路径，不能作为无权限注入的证据。
- [app/payment.py (line 101)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/payment.py:101) 的 `apply_payment_result` 和 [app/after_sales.py (line 22)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/after_sales.py:22) 的 `apply_refund_result` 自身没有操作者参数，分别凭已有支付请求、退款记录处理结果。退款另有 [app/support.py (line 78)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/support.py:78) 第 78–83 行的到期任务自动结算入口；这不是用户角色操作。

**判断。** 在附件提供的用户操作入口中，未找到无权限角色注入**他人**支付或退款结果的具体路径；上一轮据结果函数缺少操作者参数推断越权，证据不足，应撤回。若要进一步判定“任何直接调用结果函数的代码也必须鉴权”，需求还须规定结果注入方、可信调用边界及认证方式。
