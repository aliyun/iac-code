# 创建 SAG APP 客户端接入实例

## 何时采用

- 需要为出差或移动办公客户端提供上云接入，并统一管理客户端账号配额、每月免费流量与订阅时长时，创建 SAG APP 客户端接入实例；ROS 资源为 `ALIYUN::SAG::App`。
- 实例涉及预付费订购。创建前确认账号具备购买与支付条件，并先按下文“终端兼容性与生效前提”核对终端系统版本；无人值守交付需先明确自动支付策略。
- 已有 SAG APP 实例满足账号配额、流量配额与订阅需求时，复用调用方提供的 `SmartAGId`，不要重复购买订阅。需要独立订阅、独立配额或生命周期随栈管理时，才同栈创建 `ALIYUN::SAG::App`。

字段、取值与输出的完整定义以[`ALIYUN::SAG::App` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app)为准。

## 终端兼容性与生效前提

预付费订阅先付费后使用，终端不兼容时已购账号与流量只能闲置，因此兼容性核对必须发生在下单支付之前。官方《什么是智能接入网关》正文给出 App 支持的终端系统范围（来源：[什么是智能接入网关](https://help.aliyun.com/zh/sag/product-overview/what-is-sag)）：

- Windows：Windows 7 SP1 及以上。
- macOS：10.11.1 及以上。
- Android：5.0 至 10.0。
- iOS：12.0 及以上。

以上是该官方概览当前所列范围，不是对未列系统或更高版本的兼容承诺；最新支持情况以官方产品概览与 SAG App 产品指南为准。批量采购前按以下步骤判断：

1. 按操作系统类别盘点待接入终端及其系统版本，逐类对照上述范围核对是否受支持。
2. 确认落在支持范围内后，才按兼容终端数量选择满足 5 倍数的 `UserCount` 规格，确定 `Period` 与支付策略并下单支付；不要为尚未确认兼容的终端预付账号配额。
3. 对超出所列范围的系统（例如高于 10.0 的 Android 版本），不得默认“版本更新所以兼容”：先核实官方最新支持说明，确认支持后再采购；无法确认或确认不支持时，改选其他接入形态或暂缓采购，避免预付费订阅买后闲置。形态取舍见[SAG 产品形态与选型](knowledge://clouds/aliyun/products/sag/product-forms.md)。

生效链条：订阅支付成功 → 实例创建 → 在受支持终端安装 App 客户端并用客户端账号完成接入配置，访问才真正可用。仅创建 `ALIYUN::SAG::App` 实例不等于终端已安装或连接。

## 订购与支付决策

- 官方属性表的必填项为 `UserCount`、`DataPlan`、`Period`、`AutoPay` 四项，`ChargeType` 为可选。必填项、下文取值约束与两个返回值均已按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app)核实，生成模板时直接采用，不必再为“补齐全部必填属性”发起 `GetResourceType` 元数据查询或抓取资源文档网页。
- `UserCount`（Integer）：客户端账号配额，必须是 5 的正整数倍，常见示例为 `5`、`10`、`15`。按实际终端数量选择满足倍数的规格，不要为凑倍数明显超额购买。
- `DataPlan`（Integer）：系统每月赠送给每个客户端账号的免费流量规格，单位 GB，官方取值为 `5`。不要按实例总流量换算，也不要当作可自行扩容的字段。
- `Period`（Integer）：购买时长，单位月，允许 `1~9`、`12`、`24`、`36`。短期便于调整，长期需确认订阅与支付策略。
- `AutoPay`（Boolean）：必填布尔值，`true`/`false` 是布尔字面量而不是字符串取值。`true` 表示自动支付账单；官方默认值为 `false`，选择 `false` 不是免支付，需前往控制台订单中心完成支付后实例才能创建成功。模板中应显式给出业务选择的布尔值。
- `ChargeType`：可选计费方式，官方取值为 `PREPAY`（预付费）。仅在任务明确要求或需要固化计费语义时写入，不要为了“补齐默认值”而添加可选属性。
- 订购输入经模板参数交付时，类型遵循资源定义：`AutoPay` 用 Boolean，`UserCount`、`DataPlan`、`Period` 为整数（参数用 Number）。“必填且无默认值”通过不设置 `Default` 表达；ROS 参数的 `Required` 仅影响控制台前端展示、不参与参数验证（见[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不要为“显式表达必填”额外写 `Required: true`。`AllowedValues`、`Description` 等参数字段是否写入，以调用方明确列出的字段和值为准：“指定的取值限制用 AllowedValues”这类通用交付要求，指调用方逐项列出的取值限制，不是把官方 schema 约束镜像进参数的授权。调用方未列出具体取值时，不要仅因官方定义存在取值约束就为参数补写 `AllowedValues`——即使 `DataPlan` 官方仅取 `5`、`Period` 的月数是有限枚举；这些官方约束用于核对业务取值是否合法，而不是改写参数定义。`UserCount` 的“5 的正整数倍”不是有限枚举，更不得把 5、10、15 等常见示例写成取值白名单。出现输入参数类问题时，先核对逻辑 ID 绑定、派生命名与逐项引用，再检查是否把官方约束误镜像成了 `AllowedValues` 等调用方未要求的参数字段。
- `ALIYUN::SAG::App` 中的 `App` 是资源类型短名，不是模板内的资源逻辑 ID；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app)只规定类型、属性与返回值，逻辑 ID 以调用方的明确绑定为准。调用方为 App 资源指定逻辑 ID 时，用该 ID 声明资源，调用方要求以逻辑 ID 派生命名的属性参数也沿用同一标识；不要因类型短名是 App 就默认把资源命名为 `App`，也不要套用另一资源的逻辑 ID。逻辑 ID 确定后逐项核对下游：参数名、`Fn::GetAtt` 的资源目标、`Condition` 挂载的资源必须都指向同一已声明逻辑 ID；出现命名或引用错误时，先核对逻辑 ID 绑定，再核对派生命名与逐项引用。

## 输出与后续引用

- `OrderId`：购买 SAG APP 实例的订单号，适合跟踪购买流程。
- `SmartAGId`：SAG APP 实例 ID，适合后续流程引用实例本身；需要绑定访问控制时，与 ACL 的 `AclId` 一起提供给 `ALIYUN::SAG::ACLAssociation`，详见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- 官方 `Fn::GetAtt` 返回属性只有 `OrderId` 与 `SmartAGId`：从模板中已声明的 `ALIYUN::SAG::App` 资源自身读取，订单号与实例 ID 用途不同，不要互相替代，也不要用 `Ref` 资源或输入参数替代返回值，更不要把 ACL 的 `AclId` 当作 App 输出。
- 条件创建 App 时，资源与引用该资源的输出应保持同一条件，避免环境跳过资源后输出仍尝试取属性。

## 容易踩的坑

- `UserCount` 不是任意正整数，`DataPlan` 不是任意流量值，`Period` 不支持未列出的月数；先按官方约束修正取值。
- `AutoPay: false` 只是不自动支付，不代表订单免费或实例必然创建成功。
- 需要硬件 CPE 或镜像 vCPE 时，不应改用 `ALIYUN::SAG::App` 承载；先确认对应产品形态和 ROS 资源，详见[SAG 产品形态与选型](knowledge://clouds/aliyun/products/sag/product-forms.md)。
- 未覆盖字段以官方 ROS 资源 schema 为准，不按控制台或 API 字段名推断 ROS 属性层级。

返回产品入口：[智能接入网关 SAG 产品入口](knowledge://clouds/aliyun/products/sag/sag.md)。
