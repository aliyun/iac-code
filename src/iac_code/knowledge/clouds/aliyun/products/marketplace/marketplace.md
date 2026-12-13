# 云市场（Alibaba Cloud Marketplace）ROS 资源参考

云市场是阿里云的软件交易及交付平台（[产品文档](https://help.aliyun.com/zh/marketplace/)）。在 ROS 原生模板中，用 `ALIYUN::MarketPlace::Order` 把“购买云市场商品”声明为资源栈的一部分：创建该资源即发起下单，属于新建/配置型资源，不是对已有订单的只读查询，不能用于查询已有订单。本页用于模板编写与离线校验，不验证商品库存、可购性、账号权限、订单支付或云端部署结果，实际计费与订单结果以云端为准。

## 导航

- [条件切换付费类型时的计费参数排查](knowledge://clouds/aliyun/products/marketplace/order-charge-switch-troubleshooting.md)：Prepaid/Postpaid 生效与被忽略参数对照、误留时长/漏配周期的定位与修正、`Fn::If`+`ALIYUN::NoValue` 的分支属性删除写法、默认值与取值口径复核、输入参数与绑定核对。
- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板结构与最佳实践（条件部署、常用函数、嵌套栈、`Ref`/`Fn::GetAtt` 引用规则）。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范（AssociationProperty、Label、分组）。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品知识与专题导航。

## ALIYUN::MarketPlace::Order：用途、依赖与条件下单

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order)与 ROS `GetResourceType` 属性摘要核对：

- **用途与依赖**：声明一笔云市场订单，可独立创建，不强制依赖其他云资源。以 `ProductCode`（商品编码）与 `SkuCode`（规格编码）定位所购商品及规格，二者必填、须对应同一商品，不要误用其他商品或资源的编码；取值由调用方提供，通常做成无默认值的 String 参数并以 `Ref` 引用，模板不固化具体商品编码。
- **输出**：官方列出的返回属性仅 `OrderId`（订单 ID），写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "OrderId"]}`，可供 `Outputs` 或其他已声明资源使用；`OrderId` 是只读输出属性，不是可写入 `Properties` 的输入，也不能用对资源自身的 `Ref` 代替订单 ID。需要其他输出属性时先查官方 schema 确认，无法确认则明确说明。
- **条件下单**：按环境或开关决定是否下单时，用 `Fn::Equals` 比较模式参数引用（`{"Ref": "<模式参数名>"}`）与期望值定义条件（Condition），并把同一 Condition 同时挂到订单资源和引用它的输出上，使资源与输出一致地创建或跳过，避免输出引用未创建的资源。调用方要求复用模板已有 Condition 时，先核对其表达式（被比较的参数与期望值）与业务启用语义一致再引用，不凭条件名称挑选——语义相反的既有条件会让资源与输出在错误分支创建或跳过。条件写法详见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 核心选型与关键约束

- **付费类型 `ChargeType`**：包周期订阅选 `Prepaid`，按量选 `Postpaid`。模板中显式声明 `ChargeType`，不依赖默认值——官方文档正文写默认 `Postpaid`，GetResourceType 摘要写默认 `Prepaid`，两源冲突，复核方法见[排查专题](knowledge://clouds/aliyun/products/marketplace/order-charge-switch-troubleshooting.md)。调用方明确指定的取值即使等于默认值也显式写入；其余可选属性仅在要求或必填时写入。
- **周期联动**：`Postpaid` 忽略 `Duration` 与 `PricingCycle`；`Prepaid` 的 `PricingCycle` 仅 `Month`/`Year`、无默认值，与 `Duration`（月）联合决定周期，不指定即只购买一次。条件切换付费类型时误留时长或漏配周期会造成周期漏购或多付；分支对照、`Duration` 取值口径、两类错配的修正与分支属性删除写法见[排查专题](knowledge://clouds/aliyun/products/marketplace/order-charge-switch-troubleshooting.md)。
- **其余属性**：`Quantity` 购买数量默认 `1`。`Preference` 为用户自定义参数（map），内部键结构官方摘要未给出，不得凭字段名或 API/SDK 参数推断 ROS 层级，需要时查官方 schema。完整属性表见官方资源文档，不在本页复述。
- 时长/周期仅用 `Duration`/`PricingCycle`，自定义参数仅用 `Preference`；官方定义未列出 `PayPeriod`、`PayPeriodUnit`、`RenewPeriod`、`ExtraParams` 等字段，不得类比其他产品臆造属性名。
- **绑定与命名**：`ChargeType` 等属性的 `Ref` 必须指向语义一致的参数，不得误绑交付/部署开关或其他资源的输入；必填输入靠省略 `Default` 实现（`Required` 仅前端展示、不参与校验）。调用方“<业务名称>对应（或使用/为）<产品>产品的<资源短名>”即明确给出逻辑 ID：该业务名原样用于资源键、参数名前缀与 `Fn::GetAtt` 第一操作数，不得回退为资源类型短名。字段白名单、参数类型与逐项回读见[排查专题](knowledge://clouds/aliyun/products/marketplace/order-charge-switch-troubleshooting.md)。

## 字段确认与查询入口

- **查询顺序**：资源类型名、必填项、`ChargeType`/`Duration`/`PricingCycle` 联动、`OrderId` 输出与条件下单要点已在本页及[排查专题](knowledge://clouds/aliyun/products/marketplace/order-charge-switch-troubleshooting.md)核实，编写模板直接采用，不必为这些事实发起元数据查询。仅对本页未覆盖或两源口径冲突的细节（`Preference` 子键、默认值与枚举差异、版本差异）查 ROS `GetResourceType`（`ResourceType: ALIYUN::MarketPlace::Order`）或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)。
- **工具选择**：API/资源元数据查询用 `aliyun_api_doc`，文档检索用 `aliyun_doc_search`（ROS 传 `category_id=28850`，关键词用资源类型），均以出现在当前环境可用工具列表为准。
- **瞬时失败与重试**：查询工具返回“暂时不可用”类错误时，短暂等待后原样重试同一调用一次；仍失败则按临时故障处理——依据本页已核实知识与调用方明确给定的字段完成模板，并在结果中说明该查询暂时失败，不据此判定 API 或字段不受支持，不反复重试、不臆测取值。
- 查询工具不在当前环境可用工具列表中（离线模板环境常见），或网络受限、无法直接抓取官方文档 URL（如名称解析失败）时，同样依据本页已核实知识与调用方明确给定的字段完成模板，不以反复网络抓取替代已核实事实；任务必需但未确认的字段注明需查目标官方 schema，不臆测取值或云端结果。离线校验仅证明模板结构与 JSON 合法性。
