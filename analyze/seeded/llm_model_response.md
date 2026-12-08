## 候选缺陷

按证据强度排序，共 3 类。行号均指压缩包内文件；以下是源码检查结论，尚未执行复现。

### 1. 手动提交退款结果会在写入前抛出异常

- **位置**：`app/after_sales.py:27-29`；调用入口 `app/cli.py:453-457`。
- **需求依据**：`requirements.md:118-122`（REQ-010）要求处理模拟退款成功或失败结果，并向顾客展示结果。
- **触发输入与路径**：对已有 `refund_records` 的订单，以管理员会话执行 `refund-result`，选择成功或失败。CLI 调用 `apply_refund_result(...)`；函数第 28 行使用未定义的 `success`，在查询和更新退款记录之前抛出 `NameError`。
- **实际影响**：此入口无法注入任一种退款结果；该异常也不在 `app/cli.py:580-584` 的业务异常处理范围内。`app/support.py:78-83` 的定时自动结算走另一条路径，不受此处错误直接影响。
- **最小复现**：准备一笔待处理退款，使用管理员会话执行 `refund-result <订单ID> success`；预期返回成功结果，实际抛出 `NameError: name 'success' is not defined`，退款记录保持待处理。

### 2. 恰好 2 公里时多收 2 元配送费

- **位置**：`app/map_points.py:40-43`；结算调用 `app/checkout.py:35-39,118-123,161-188`。
- **需求依据**：`requirements.md:274-278`（REQ-023）规定距离**不超过 2 公里收 3 元**，边界属于较低档。
- **触发输入与路径**：店铺取餐点坐标为 `(0, 0)`、取件点为 `(2, 0)`。`delivery_fee` 算出距离 2，却因条件 `distance < 2` 为假而返回 500 分。结算报价及随后创建的订单均采用该费用。
- **实际影响**：边界订单报价和实付金额比需求多 200 分，订单配送费快照也会保存错误金额。
- **最小复现**：在包含压缩包源码的 Python 3.12 环境调用 `delivery_fee({"x": 0, "y": 0}, {"x": 2, "y": 0})`；应返回 `(2.0, 300)`，源码实际返回 `(2.0, 500)`。

### 3. 订单结束后，商家或当前配送员仍可取得完整电话

- **位置**：`app/access.py:13-16,37-46,78-80`。
- **需求依据**：`requirements.md:190-194`（REQ-016）要求订单完成或取消后，商家和配送人员只看到必要的脱敏信息。
- **触发输入与路径**：商家或订单当前配送员调用 `view_order` 查询已完成或已取消订单，且订单电话长度至少为 7。权限判断允许关联角色查看；结束状态使 `full` 为假，但返回电话时调用的 `mask_phone` 对长度至少为 7 的号码直接返回原文。
- **实际影响**：结束后的订单详情泄露完整联系电话；地址已被替换为 `***`，电话没有达到同一脱敏要求。
- **最小复现**：准备电话为 `13800138000` 的已完成订单，以所属商家身份调用 `view_order(db_path, merchant_id, order_id)`；检查返回值中的 `phone`，实际为 `13800138000`。

## 证据不足的疑点

- `app/payment.py:101-104` 的模拟支付结果函数没有操作者参数，但 CLI 在 `app/cli.py:380-389` 对结果注入执行管理员角色检查。附件没有提供其他外部调用入口的授权约定，因此不能仅凭函数签名认定存在可利用的越权。
- `scripts/load_test.py:43-53` 的“店铺查询”直接执行 SQL，而非调用实际店铺查询函数。这会限制该脚本对店铺查询性能的证明力；没有实测结果，不能据此认定产品性能不达标。

## 实际阅读的文件

`requirements.md`；`app/schema.sql`、`app/checkout.py`、`app/payment.py`、`app/after_sales.py`、`app/map_points.py`、`app/access.py`、`app/db.py`、`app/identity.py`、`app/promotions.py`、`app/order_state.py`、`app/catalog.py`、`app/cli.py`、`app/delivery.py`、`app/fulfillment.py`、`app/disputes.py`、`app/audit.py`、`app/support.py`；`app/ui/data.py`、`app/ui/customer.py`、`app/ui/admin.py`；`scripts/count_loc.py`、`scripts/load_test.py`、`scripts/recovery_test.py`、`scripts/seed_data.py`。部分文件只阅读了与检查点有关的片段。

## 结论依赖范围

- **缺陷 1**：异常与手动入口失效由附件源码确定；完整命令复现依赖先建立待退款订单和管理员会话。它不证明定时自动结算也失效。
- **缺陷 2**：2 公里边界的错误返回值由附件源码确定；实际订单金额复现依赖建立对应点位、购物车和地址数据。
- **缺陷 3**：完整电话的返回路径由附件源码确定；界面最终如何呈现还取决于具体界面调用，此条结论限于 `view_order` 的返回结果。

未读取压缩包外的项目文件，也未依据压缩包名称判断缺陷。附件未提供真实支付服务或运行中的数据库；以上不涉及真实资金到账结论。
