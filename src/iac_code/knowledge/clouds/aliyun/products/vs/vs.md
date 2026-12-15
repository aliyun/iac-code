# 阿里云视频监控（VS）产品入口

阿里云视频监控（Video Surveillance，VS）用于创建和管理视频监控空间（分组），在空间上集中配置设备/流接入方式、播放协议、播流域名、推流域名、所属服务中心、按需拉流和状态回调。本入口适用于原生 ROS 模板中的 `ALIYUN::VS::Group`；其他 VS 资源类型不在当前结论内，使用前先核对官方 ROS 资源目录或 `ROS/GetResourceType`。字段、默认值与输出依据[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)。

## 核心选型

- 生命周期归属优先：空间需要由当前 ROS 栈创建和管理时，声明 `ALIYUN::VS::Group`；空间已存在且只需引用时，不要重复创建同语义空间，改由调用方提供既有标识，或先核对环境支持的查询/导入机制。
- 接入与播放分开决策：`InProtocol` 决定空间接入方式，`OutProtocol` 决定播放方式，两者不能互相套用。协议取值、多值写法和 `PushDomain` 的条件边界见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。
- 域名与地域由调用方提供：`PlayDomain`、`PushDomain` 只承载域名取值，`Region` 表示空间所属服务中心。官方摘要未声明该资源会创建、验证或绑定域名；申请、备案、解析等前置流程见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)。
- 可选能力按业务写入：`App` 官方默认值为 `live`，`LazyPull` 官方默认值为 `false`；`Callback`、`Description`、`Enabled` 分别用于状态回调、描述与启用状态。没有业务要求或调用方明确取值时，不要为了“看起来完整”而补默认值。
- 输出空间标识优先使用 `Id`；`GbId`、`GbIp`、`GbPort` 仅适用于国标（`gb28181`）接入空间，语义与依赖边界见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。

## 关键边界

- 创建空间必须满足官方摘要列出的必填字段：`InProtocol`、`Name`、`OutProtocol`、`PlayDomain`、`PushDomain`、`Region`。`PushDomain` 被列为必填，同时官方说明其仅适用于 `rtmp` 接入空间；`gb28181` 空间不能仅凭该说明省略字段。
- 官方摘要中的属性均为标量 string/boolean，业务属性全部写在资源 `Properties` 下；不要按 API/SDK 字段名推断 ROS 嵌套结构。
- 官方摘要未声明该资源对其他 ROS 资源的强制创建依赖。同栈确需多个空间时，每个 `ALIYUN::VS::Group` 独立满足必填约束；协议、域名和地域取值不自动共享。
- `Enabled` 官方默认 `false`，未显式写 `true` 的新建空间默认未启用；它只表示空间是否启用，需要按环境选择“创建/跳过资源”时用模板层条件机制，不要当作资源创建开关。
- 外部输入与资源返回值分开：参数层“必填且无默认值”靠不写 `Default` 实现，`Required` 仅在前端体现效果、不参与参数校验；逐项绑定、类型映射与输出取值见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)。
- 迁移既有空间或修改栈内空间属性时，按[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)中“配置迁移与既有空间的更新边界”一节的按序查阅路径执行，步骤与待核实项以该节为唯一出处。
- 空间经模板创建成功但设备接入或播放异常时，不要先改域名或重建空间：按[视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)的条件顺序核对（启用状态 → 接入协议 → 域名生效范围 → 播放协议 → 国标输出适用性），每步依据、协议变更连带影响与变更决策以该专题为唯一出处。

## 专题

- [视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)：字段能力、协议与域名条件、可选能力、输出语义和易错边界。
- [视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)：同栈创建或复用已有空间、配置迁移与既有空间的更新边界、外部依赖、字段写入取舍、外部输入与输出引用复核和资料核对边界。
- [视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)：创建成功但设备接入或播放异常时的症状分诊、按条件排序的排查路径、每步依据、协议变更连带影响与变更决策。

## 核对入口

- [`ALIYUN::VS::Group` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)：核对字段必填性、类型、完整取值和输出语义。
- 本库已附官方来源的结论（含字段名与输出名的原文拼写）直接采用，不重复联网核对；仅未覆盖、冲突或需完整枚举时查官方资源定义或 `ROS/GetResourceType`，同一来源一次不可达即停止、不重试；未确认项保持未知，不推断缺失约束。查证细则见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“资料核对边界”。
