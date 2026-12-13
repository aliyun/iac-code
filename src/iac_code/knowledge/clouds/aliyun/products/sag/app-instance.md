# 创建 SAG APP 客户端接入实例

## 何时采用

- 需要为出差或移动办公客户端提供上云接入，并统一管理客户端账号配额、每月免费流量与订阅时长时，创建 SAG APP 客户端接入实例；ROS 资源为 `ALIYUN::SAG::App`。
- 实例涉及预付费订购。创建前确认账号具备购买与支付条件；无人值守交付需先明确自动支付策略。
- 已有 SAG APP 实例满足账号配额、流量配额与订阅需求时，复用调用方提供的 `SmartAGId`，不要重复购买订阅。需要独立订阅、独立配额或生命周期随栈管理时，才同栈创建 `ALIYUN::SAG::App`。

字段、取值与输出的完整定义以[`ALIYUN::SAG::App` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app)为准。

## 订购与支付决策

- `UserCount`：客户端账号配额，必须是 5 的正整数倍，常见示例为 `5`、`10`、`15`。按实际终端数量选择满足倍数的规格，不要为凑倍数明显超额购买。
- `DataPlan`：系统每月赠送给每个客户端账号的免费流量规格，单位 GB，官方取值为 `5`。不要按实例总流量换算，也不要当作可自行扩容的字段。
- `Period`：购买时长，单位月，允许 `1~9`、`12`、`24`、`36`。短期便于调整，长期需确认订阅与支付策略。
- `AutoPay`：必填布尔值。`true` 表示自动支付账单；官方默认值为 `false`，选择 `false` 不是免支付，需前往控制台订单中心完成支付后实例才能创建成功。模板中应显式给出业务选择的布尔值。
- `ChargeType`：可选计费方式，官方取值为 `PREPAY`（预付费）。仅在任务明确要求或需要固化计费语义时写入，不要为了“补齐默认值”而添加可选属性。

## 输出与后续引用

- `OrderId`：购买 SAG APP 实例的订单号，适合跟踪购买流程。
- `SmartAGId`：SAG APP 实例 ID，适合后续流程引用实例本身；需要绑定访问控制时，与 ACL 的 `AclId` 一起提供给 `ALIYUN::SAG::ACLAssociation`，详见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- 取属性时使用已声明 App 资源自身的输出，不要把 ACL 的 `AclId` 当作 App 输出。
- 条件创建 App 时，资源与引用该资源的输出应保持同一条件，避免环境跳过资源后输出仍尝试取属性。

## 容易踩的坑

- `UserCount` 不是任意正整数，`DataPlan` 不是任意流量值，`Period` 不支持未列出的月数；先按官方约束修正取值。
- `AutoPay: false` 只是不自动支付，不代表订单免费或实例必然创建成功。
- App 实例创建不等于客户端已经安装或连接；终端侧仍需完成客户端接入。
- 需要硬件 CPE 或镜像 vCPE 时，不应改用 `ALIYUN::SAG::App` 承载；先确认对应产品形态和 ROS 资源，详见[SAG 产品形态与选型](knowledge://clouds/aliyun/products/sag/product-forms.md)。
- 未覆盖字段以官方 ROS 资源 schema 为准，不按控制台或 API 字段名推断 ROS 属性层级。

返回产品入口：[智能接入网关 SAG 产品入口](knowledge://clouds/aliyun/products/sag/sag.md)。
