# 核实 Hologres 资源字段与模板校验

何时采用：离线摘要未覆盖某个字段、描述或枚举被截断、需要确认 schema 版本差异，或要在交付前判断模板校验能证明什么。本页只处理 Hologres 两类资源的字段核实与校验边界，不重复资源选型与配置条件。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

## 核实顺序

1. 先看随任务提供的离线官方产品资料（字段摘要与来源 URL），它已足以确认多数必填项与枚举。
2. 字段不足或被截断时查 ROS 资源元数据 `GetResourceType`：用 `aliyun_api_doc`，或环境提供 `aliyun_api` 时直接调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。ROS OpenAPI 版本为 `2019-09-10`（`GetResourceType`、`ValidateTemplate` 等接口通用）。ROS 资源类型是全局资源，查询任一地域即可，不必遍历地域。
3. 仍不足时用 `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`），或直接阅读官方资源文档：[ALIYUN::Hologram::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)、[DATASOURCE::Hologram::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)。

资源类型名要逐字传入（`ALIYUN::Hologram::Instance` 或 `DATASOURCE::Hologram::Instance`），两类资源的必填项、枚举与输出各自独立核对，不能互相类推。

## 校验能证明什么

- 离线校验证明的是模板可解析、必填属性齐全、属性名与枚举取值落在官方 schema 内、引用目标与输出属性名合法。
- 环境提供 ROS `ValidateTemplate` 执行工具时可用其校验模板；它同样只覆盖模板结构与字段一致性。
- 可用区库存、可售规格、账号权限、实际创建与查询结果、运行时健康都不在上述校验范围内，以云端执行为准。工具不可用时不得宣称云端校验或部署已执行。
- 计费相关字段仅描述 schema 语义，不构成计费或部署能力承诺。

## 查询不可用时怎么降级

- 查询工具未随环境提供，或元数据临时不可用、文档检索 DNS 解析失败：改用已核实字段，把未覆盖项标注“待核实”并给出查询目标（官方文档 URL 或 `GetResourceType` 加资源类型）。元数据临时不可用属于临时故障：短暂等待后对同一调用重试一次，仍失败则如实报告临时故障再降级，不无限重试。临时不可用不等于能力不支持，也不据此虚构字段值。
- 工具报“输入无效”（input is invalid）属于调用参数错误，不是临时故障：核对并修正 product、action、version、region 与参数后重调，而不是原样重试。
- 不无限重试、不重复读取未变化内容；无法确认的项在交付说明中写明查询目标，不写入未核实的取值或云端执行结果。

## 本产品当前待核实项

以下细节在离线摘要中被截断或未展开，使用前按上述顺序核实，不要凭字段名推断：

- 创建资源：`Cpu` 完整规格列表与计算节点对应关系；`Endpoints` 与 `Tags` 的列表项结构；`AutoPay` 与 `ScaleType` 的完整适用条件；`Shared` 形态的完整描述；`Follower` 与 `LeaderInstanceId` 的条件必填关系；`PricingCycle` 在后付费下的周期限制；`StorageSize`、`ColdStorageSize` 的取值范围与步长；`Ref` 的返回值。详见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- 查询资源：输出 `Instance` 的类型与内部结构；`RefreshOptions` 的 `Always` 语义与默认值；`Ref` 的返回值。详见[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。
- 资源字段可能随 schema 版本变化，未覆盖字段与版本差异使用前查询目标官方 schema。
