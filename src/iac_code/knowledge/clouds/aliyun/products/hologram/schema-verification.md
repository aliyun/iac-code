# 核实 Hologres 资源字段与模板校验

何时采用：离线摘要未覆盖某个字段、描述或枚举被截断、需要确认 schema 版本差异，或要在交付前判断模板校验能证明什么。本页只处理 Hologres 两类资源的字段核实与校验边界，不重复资源选型与配置条件。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

## 核实顺序

1. 先判断是否需要外查：产品入口与专题中标注官方来源的结论已核实（如数据源唯一必填 `InstanceId`、`RefreshOptions` 的 `Always`/`Never`、唯一 `Fn::GetAtt` 输出 `Instance` 为 `Map`、创建资源五项必填与计费联动），直接据此写模板，不必再联网重复确认同一字段；外查只针对未覆盖、被截断或标“待核实”的项。待核实项若不改变本次交付写法（如需求已明确指定引用表达式），也不构成外查理由：按需求书写，在交付说明注明待核实与查询目标即可。
2. 需要外查时先看随任务提供的离线官方产品资料（字段摘要与来源 URL），它已足以确认多数必填项与枚举。官方资源正文与 schema 属性摘要互补：摘要未列 AllowedValues 不代表字段没有取值限制（如 `ScaleType` 方向规则、`ProductCode` 枚举、`Cpu` 规格表、`PricingCycle` 计费联动均由官方正文给出），摘要截断时先对照正文再考虑 API 查询。
3. 字段不足或被截断时查 ROS 资源元数据 `GetResourceType`：用 `aliyun_api_doc`，或环境提供 `aliyun_api` 时直接调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。ROS OpenAPI 版本为 `2019-09-10`（`GetResourceType`、`ValidateTemplate` 等接口通用）。ROS 资源类型是全局资源，查询任一地域即可，不必遍历地域。
4. 仍不足时用 `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`），或直接阅读官方资源文档：[ALIYUN::Hologram::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)、[DATASOURCE::Hologram::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)。

资源类型名要逐字传入（`ALIYUN::Hologram::Instance` 或 `DATASOURCE::Hologram::Instance`），两类资源的必填项、枚举与输出各自独立核对，不能互相类推。

资源属性层与模板参数层分开核实：属性名、必填性、允许更新、枚举与输出属性查资源定义；参数层字段（`Type`、`Default`、`Required`、`AllowedValues`、`NoEcho`）不属于资源 schema，查[官方模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，具体写法判断见[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)。

## 校验能证明什么

- 离线校验证明的是模板可解析、必填属性齐全、属性名与枚举取值落在官方 schema 内、引用目标与输出属性名合法。
- 环境提供 ROS `ValidateTemplate` 执行工具时可用其校验模板；它同样只覆盖模板结构与字段一致性。
- 可用区库存、可售规格、账号权限、实际创建与查询结果、运行时健康都不在上述校验范围内，以云端执行为准。工具不可用时不得宣称云端校验或部署已执行。
- 计费相关字段仅描述 schema 语义，不构成计费或部署能力承诺。

## 查询不可用时怎么降级

- **环境无网络**（查询工具未随环境提供，或文档检索、网页抓取报 DNS 解析失败/域名无法解析）：这不是元数据服务的临时故障，重试同一调用或改用另一个联网工具都会同样失败。直接改用本页与专题中已核实字段完成交付，把未覆盖项标注“待核实”并给出查询目标（官方文档 URL 或 `GetResourceType` 加资源类型），不反复尝试联网，也不据此虚构字段值。
- **元数据服务临时故障**（服务侧临时错误或超时，而非域名解析失败）：短暂等待后对同一调用重试一次，仍失败则如实报告临时故障再降级，不无限重试。临时不可用不等于能力不支持。
- 工具报“输入无效”（input is invalid）属于调用参数错误，不是临时故障：核对并修正 product、action、version、region 与参数后重调，而不是原样重试。
- 不无限重试、不重复读取未变化内容；无法确认的项在交付说明中写明查询目标，不写入未核实的取值或云端执行结果。

## 已核实结论（原待核实项已澄清）

以下条件已由官方正文明确（默认来源为[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)，另注来源者除外），不再列为待核实；具体规则只在对应专题维护，本页不重复：

- 查询资源 `DATASOURCE::Hologram::Instance`：`RefreshOptions` 默认 `Never`（更新资源栈时从不刷新数据源资源），`Always` 为每次更新资源栈都刷新；唯一 `Fn::GetAtt` 输出 `Instance` 为 `Map`，含 `PaymentType`、`Cpu`、`StorageSize`、`Status` 等实例信息字段（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）。过期配置风险与选择规则见[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。
- 变配 `ScaleType` 的完整适用条件：方向与数值一致性、空字段维持原规格、至少一项严格变化、不可混合升降。判定与修正写法见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- `PricingCycle` 与计费方式的联动（预付费仅 `Month`、后付费仅 `Hour`）及 `Shared` 的默认周期，见同一专题的计费联动一节。
- `Cpu` 常见规格与计算节点对应、体验规格与工单门槛、`Shared` 无需指定规格，见同一专题的规格一节。
- `ResourceGroupId` 为空取账号默认资源组；`ProductCode` 为 string 型产品/计费代码，官方正文给出取值枚举且不允许更新，见同一专题的属性说明。
- ROS 模板参数层：`Type` 官方仅支持 `String`、`Number`、`CommaDelimitedList`、`Json`、`Boolean`；`Required` 仅影响前端表单展示、不参与校验，必填由不设置 `Default` 保证（[官方模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。写法见[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)。

## 本产品当前待核实项

以下细节在离线摘要中被截断或未展开，使用前按上述顺序核实，不要凭字段名推断：

- 创建资源：超出官方常见列表的更大 `Cpu` 可售规格（1024 核以上需工单）；`Endpoints` 与 `Tags` 的列表项结构；`AutoPay` 的完整适用条件；`Shared` 形态的完整能力语义；`Follower` 与 `LeaderInstanceId` 的条件必填关系；`StorageSize`、`ColdStorageSize` 的取值范围与步长；`Ref` 的返回值；栈更新是原地变配还是替换。详见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- 查询资源：`Status`（实例状态）的取值枚举（官方数据源正文仅描述为“实例状态”，未给出取值，状态判定前查官方数据源文档）；`Instance`（`Map`）内部字段在模板中的取值写法；`Ref` 的返回值。详见[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。
- 资源字段可能随 schema 版本变化，未覆盖字段与版本差异使用前查询目标官方 schema。
