# 阿里云视频监控（VS）产品入口

阿里云视频监控（Video Surveillance，VS）用于创建和管理视频监控空间（分组），在空间上集中配置设备/流接入方式、播放协议、播流域名、推流域名、所属服务中心、按需拉流和状态回调。本入口适用于原生 ROS 模板中的 `ALIYUN::VS::Group`；其他 VS 资源类型不在当前结论内，使用前先核对官方 ROS 资源目录或 `ROS/GetResourceType`。字段、默认值与输出依据[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)。

## 核心选型

- 生命周期归属优先：空间需要由当前 ROS 栈创建和管理时声明 `ALIYUN::VS::Group`；空间已存在且只需引用时不重复创建同语义空间，改由外部提供既有标识或先核对环境支持的查询/导入机制。同栈确需多个空间时逐个独立满足必填约束，协议、域名和地域取值不自动共享。判断与复用机制见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)。
- 接入与播放分层：`InProtocol` 决定接入方式，`OutProtocol` 决定播放方式，不能互相套用。官方仅对 `OutProtocol` 声明英文逗号多值，`InProtocol` 未获多值声明、单空间混合接入能力未核实：兼有国标设备与推流端时不套用播放协议的逗号写法、不预写组合取值，先核实目标 schema 的取值约束与官方能力，再决定共用或按接入方式拆分空间。判定顺序与保守设计见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“混合接入源的空间划分”。
- 域名与地域由外部提供：`PlayDomain`、`PushDomain` 只承载域名取值，`Region` 表示空间所属服务中心；官方摘要未声明本资源会创建、验证或绑定域名，前置流程见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“前置依赖与外部配置”。
- 可选能力按业务写入：`App`、`Callback`、`Description`、`Enabled`、`LazyPull` 没有业务要求或明确取值时，不为“看起来完整”补默认值；默认值与约束见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。
- 输出与条件字段：空间标识用 `Id`；`GbId`、`GbIp`、`GbPort` 仅国标（`gb28181`）接入空间适用，`PushDomain` 仅 `rtmp` 接入生效。条件字段与输出语义见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“接入、播放、域名与应用”“输出属性”。

## 关键边界

- 创建前按[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)核对必填字段；`PushDomain` 必填不等于生效，`gb28181` 空间也不能据此省略。
- 官方摘要未声明本资源对其他 ROS 资源的强制创建依赖；域名、回调服务、权限与开通状态属于环境事实，前置确认见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“前置依赖与外部配置”。
- `Enabled` 只表示空间是否启用，不是资源创建开关；按环境“创建/跳过资源”用模板层条件机制，默认值与状态判断见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。
- 外部输入先分类再生成参数：属性名、参数名与资源逻辑 ID 是三层标识，不自动同名；调用方明确给出的固定值或绑定优先占用输入通道，已承接属性不再生成默认参数，其余输入仍按调用方约定逐个建参数（默认命名只决定名字，不减少参数，schema 默认值不算显式输入），同一属性至多一个参数；输出只引用本创建资源实际返回的属性并匹配接入条件，不用输入参数或只读查询类资源输出顶替。生成顺序与逐项复核（绑定、命名冲突、去重、类型映射、`Default` 与参数元数据、`Fn::GetAtt`、资源与输出的条件一致性）见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“外部输入与输出引用的复核”。
- 模板顶层结构按[官方模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)与调用方要求收敛：`ROSTemplateFormatVersion` 必选（`2015-09-01`），不因“只用要求字段”省略；未要求的 `Description`、`Metadata` 等可选段不添加。字段与参数层取舍见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“字段写入取舍”。
- 迁移既有空间或修改栈内空间属性时，按[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“配置迁移与既有空间的更新边界”执行，保留现值比对与待核实项。
- 空间创建成功但设备接入或播放异常时，不要先改域名或重建空间：按[视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)的条件顺序核对。

## 专题

按需读取：生成模板与复核参数/输出先读“创建与复用”；字段能力与取值条件查“能力与约束”；“常见故障与配置排查”只用于创建成功后的接入/播放异常。

- [视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)：必填/可选字段、混合接入源的空间划分、协议与域名条件、可选能力默认值、输出语义和易错边界。
- [视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)：同栈创建或复用已有空间、配置迁移与更新边界、外部依赖、字段写入取舍、外部输入与输出引用复核、schema 核对边界。
- [视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)：创建成功后接入/播放异常的条件顺序、协议变更连带影响与变更决策；创建阶段症状由该专题分诊回创建与复用专题。

## 核对入口

- [官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)：核对字段必填性、类型、完整取值和输出语义。
- 查询顺序：本入口与专题已记录的官方结论（必填性、类型、默认值、返回值、条件生效）直接作为生成依据，不重复联网复核同一页面；仅未覆盖、冲突、完整枚举或待核实项才查询，同一入口失败一次即改用 `ROS/GetResourceType` 或保持未知，不重复重试、不引入未验证示例。参数语法与核对边界见[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“资料核对边界”。
