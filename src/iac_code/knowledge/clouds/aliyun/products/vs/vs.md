# 阿里云视频监控（VS）产品入口

阿里云视频监控（Video Surveillance，VS）用于创建和管理视频监控空间（分组），在空间上集中配置设备/流接入方式、播放协议、播流与推流域名、所属服务中心、启用状态、按需拉流和状态回调。本入口适用于原生 ROS 模板中的 `ALIYUN::VS::Group`（官方用途：创建业务空间）；其他 VS 资源类型不在当前结论内，先核对官方 ROS 资源目录或 `ROS/GetResourceType`。字段必填性、类型、默认值、允许更新与返回值依据[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)。

## 核心选型

- 生命周期归属优先：空间由当前栈创建和管理时声明 `ALIYUN::VS::Group`；已存在且只需引用时不新建同语义副本，改由外部提供既有标识或先核对官方查询/导入机制。同栈多个空间逐个独立满足必填约束，协议、域名和地域取值不自动共享。见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)。
- 接入与播放分层：`InProtocol` 管设备/流接入，`OutProtocol` 管播放端取流，不能互相套用。官方只对 `OutProtocol` 声明英文逗号多值，`InProtocol` 多值与单空间混合接入能力未获官方声明，不预写组合取值。同时含国标设备与推流端时按[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“混合接入源的空间划分”判定合并或拆分；已给定接入方式或空间数量时按其结构执行，不预先拆分或新增空间。
- 域名与地域由外部提供：`PlayDomain`、`PushDomain` 只承载域名取值，`Region` 表示空间所属服务中心。官方摘要未声明本资源会创建、验证或绑定域名，也未声明对其他 ROS 资源的强制创建依赖；域名、回调服务、权限与开通状态的前置确认见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“前置依赖与外部配置”。
- 可选能力按业务写入：`App`、`Description`、`Enabled`、`LazyPull` 无业务要求或明确取值时不为“看起来完整”补默认值；调用方明确要求保留的可选字段必须写入，即使等于服务默认值。默认值与约束见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。
- 状态回调按事件需求判定：需要在设备状态或流状态更新后触发外部处理时，显式确认并配置 `Callback`，无需求可省略；`Enabled`、`LazyPull` 不是状态通知能力。采用条件与未核实边界见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“状态回调的采用条件与能力边界”。
- 输出与条件字段：空间标识用 `Id`；`GbId`、`GbIp`、`GbPort` 仅国标（`gb28181`）接入空间适用，`PushDomain` 仅 `rtmp` 接入生效。输出语义见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“输出属性”。

## 关键边界

- 必填性与生效范围是两件事：`PushDomain` 在 schema 中必填，但只在 `InProtocol` 为 `rtmp` 时生效，`gb28181` 空间也不能据此省略；`Enabled` 只表示空间是否启用（官方默认 `false`），不是资源创建开关，按环境创建/跳过资源用模板层条件机制。
- 外部输入先分类再生成参数：属性名、参数名与资源逻辑 ID 是三层标识，不自动同名；调用方明确给出的固定值或绑定优先占用输入通道，已承接属性不再生成默认参数，其余输入按调用方约定逐个建参数（默认命名只决定名字，不减少参数），同一属性至多一个参数；输出只引用本创建资源实际返回的属性，不用输入参数或只读查询类资源输出顶替。逐项复核顺序见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“外部输入与输出引用的复核”。
- 模板顶层结构按[官方模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)与调用方要求收敛：`ROSTemplateFormatVersion` 必选（`2015-09-01`），不因“只用要求字段”省略；未要求的顶层可选段、参数层元数据与输出层可选字段不主动添加，见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“字段写入取舍”。
- 迁移既有空间或修改栈内空间属性时，先核对唯一不可更新属性 `App` 与现值，再逐项处理其余允许更新属性；替换行为与删除保护官方未给结论，按[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“配置迁移与既有空间的更新边界”执行。
- 空间创建成功但设备接入或播放异常时，不要先改域名或重建空间：按[视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)的条件顺序核对；创建阶段报错或输出取不到值由该专题分诊回创建与复用专题。

## 专题

按需读取，不必全读。

- [视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)：必填与可选字段、混合接入划分、协议与域名条件、状态回调的采用条件与能力边界、输出语义。
- [视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)：生成模板与复核参数/输出时读；创建或复用、迁移更新、外部依赖、字段写入取舍、资料核对边界。
- [视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)：只用于创建成功后的接入/播放异常；条件顺序与协议变更决策。

## 核对入口

- 资料分工：字段必填性、类型、完整取值、允许更新与返回值查[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)；目标 schema 的版本差异或摘录未覆盖项用 `ROS/GetResourceType` 核对；混合接入、回调送达等运行时能力需官方产品或操作文档，schema 本身不能证明。
- 查询顺序：本入口与专题已记录的官方结论（字段清单、必填性、类型、默认值与返回值）就是最终生成依据，同一字段问题判定一次即进入生成，不为“再确认一次更保险”反复自我复核或联网抓取同一页面；仅未覆盖、冲突、完整枚举或待核实项才查询，一次只走一个入口，域名解析或连接失败即在线渠道整体不可用，保持未知并按已记录结论生成，不换工具反复探路。参数语法与核对边界见[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“资料核对边界”。
