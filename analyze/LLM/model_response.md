## 需求规则与核查结果

`requirements.md` 要求：建单时占用库存，付款成功不再扣库存；待付款超时及制作前的指定取消场景只恢复一次库存，退款过程不增加库存（REQ-005）。付款须在下单后十分钟内完成；失败时说明原因并允许期限内重试，未决结果不得重复发起，迟到的成功结果须转退款（REQ-006）。取消须按订单阶段处理，退款不使已取消订单恢复履约（REQ-007、REQ-009、REQ-010）。报价变化须重新确认，同一次结算确认只能建一单（REQ-004、REQ-013）。

按证据强度，目前有 **1 项具备完整源码路径的候选缺陷**。建单的库存条件更新、`BEGIN IMMEDIATE` 事务、同一确认标识的重复提交，以及取消时的库存恢复标记，未见足以列为缺陷的完整反例。

## 候选缺陷：支付失败可不记录原因

1. **位置**：[app/payment.py (line 101)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/payment.py:101) 的 `apply_payment_result`，关键行 107、125–129、153–154；调用入口见 [app/cli.py (line 427)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/cli.py:427) 的 427–431 行。
2. **规则**：REQ-006 第 70、72 行要求支付失败时明确提示原因，并允许付款期限内重试。
3. **触发条件**：一笔尚在十分钟期限内、状态为 `pending_payment` 的订单，已有结果为 `pending` 的支付请求；调用 `apply_payment_result(path, request_id, False)`，省略默认值为空字符串的 `reason`。
4. **代码路径**：空 `reason` 未经校验；第 107 行将结果设为 `failed`；第 127–129 行把空字符串写入 `failure_reason`；第 153–154 行返回失败结果。订单仍为待付款，可以再次发起付款，但这次失败没有可供展示的原因。
5. **影响与最小复现**：按源码正常流程建单、调用 `start_payment`，再以上述参数调用 `apply_payment_result`；查询该支付记录可见 `result='failed'`、`failure_reason=''`。这违反失败原因要求，也使调用方无法据记录给出具体失败说明。
6. **未提供信息**：源码未给出模拟支付失败原因的固定枚举或外部支付方约定；因此不能断定应填写哪一种原因。即使有外部调用约定，当前函数及随附 CLI 入口仍未强制它。

## 证据不足的疑点

- [app/after_sales.py (line 168)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/after_sales.py:168) 批准制作后取消时只更新订单和退款记录，未同步改写 `delivery_tasks.status`。不过配送操作会重新核对订单状态，[app/delivery.py (line 173)](/C:/Users/thinkpad/Documents/Codex/2026-12-07/prompt-requirements-md-app-scripts-python/work/source/app/delivery.py:173) 会拒绝已取消订单的后续取餐；现有证据不足以证明仍能继续配送，故不计为候选缺陷。
- `apply_payment_result`、`apply_refund_result` 没有操作者参数。它们是模拟结果处理入口；附件未定义结果注入方的身份边界，不能仅凭这一点认定越权。

## 实际阅读的文件

完整阅读：`requirements.md`；`app/checkout.py`、`payment.py`、`after_sales.py`、`fulfillment.py`、`db.py`、`support.py`、`identity.py`、`schema.sql`、`access.py`。

按相关行阅读：`app/delivery.py`、`catalog.py`、`promotions.py`、`map_points.py`、`cli.py`、`ui/customer.py`、`ui/courier.py`、`ui/data.py`；`scripts/recovery_test.py`。未读取压缩包外的项目文件，也未运行未提供的测试。
