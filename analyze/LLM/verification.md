# 大语言模型候选缺陷的人工核查

核查环境：Python 3.12.6；在 `code` 目录使用 `.venv/Scripts/python.exe`。两次复现各自调用 `seed_demo` 建立临时 SQLite 数据库，执行后删除临时目录。源码没有在核查中修改。

## LLM-1

1. 使用 `confirm_checkout`、`create_order`、`start_payment`、`apply_payment_result` 建立已付款订单。
2. 使用 `disable_store` 取消订单并生成退款记录。
3. 使用 `apply_refund_result(path, order_id, False, "old failure")` 注入首次失败，使用 `retry_failed_refund(path, "admin-demo", order_id)` 重试。
4. 再次注入同一失败结果，随后使用 `apply_refund_result(path, order_id, True)` 注入成功，查询 `refund_records`。

实际输出：

```text
refund first failure: failed
refund retry: pending
refund old failure replay: failed
refund success callback: PaymentError 同一退款出现冲突结果
refund final: ('failed', 'old failure')
```

代码对照：`code/app/after_sales.py:30-47` 根据订单号及当前 `result` 接受结果；`:197-200` 在重试时把同一条记录改回 `pending`。接口没有标识结果所属的重试轮次。

## LLM-2

1. 建立已付款订单，由商家接单，顾客调用 `request_cancellation`。
2. 将时间设为提交申请六分钟后，先调用 `run_due_jobs(path, later)`，再由原商家调用 `decide_cancellation(path, "merchant-demo", request_id, True, later)`。
3. 查询 `scheduled_jobs` 和 `cancellation_requests`。

实际输出：

```text
escalation job: completed
merchant decision: approved
cancellation final: ('approved', 'merchant-demo')
```

代码对照：`code/app/after_sales.py:158-160` 只检查管理员的最早接手时间；商家没有最晚处理时间检查。`code/app/support.py` 的任务执行分支未处理 `cancel_escalation`，但到期任务被标记为 `completed`。后一项是人工核查补充发现。
