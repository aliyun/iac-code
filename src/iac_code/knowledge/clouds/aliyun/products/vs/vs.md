# 阿里云视频监控（VS）产品入口

阿里云视频监控（Video Surveillance，VS）用于创建和管理视频监控空间（分组），在空间上集中配置设备/流接入方式、播放协议、播流域名、推流域名、所属服务中心、按需拉流和状态回调。本入口适用于原生 ROS 模板中的 `ALIYUN::VS::Group`；其他 VS 资源类型不在当前结论内，使用前先核对官方 ROS 资源目录或 `ROS/GetResourceType`。字段、默认值与输出依据[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)。

## 核心选型

- 生命周期归属优先：空间需要由当前 ROS 栈创建和管理时，声明 `ALIYUN::VS::Group`；空间已存在且只需引用时，不要重复创建同语义空间，改由调用方提供既有标识，或先核对环境支持的查询/导入机制。
- 接入与播放分开决策：`InProtocol` 决定空间接入方式，`OutProtocol` 决定播放方式，两者不能互相套用。协议取值、多值写法和 `PushDomain` 的条件边界见[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。
- 域名与地域由调用方提供：`PlayDomain`、`PushDomain` 只承载域名取值，`Region` 表示空间所属服务中心。官方摘要未声明该资源会创建、验证或绑定域名；申请、备案、解析等前置流程见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)。
- 可选能力按业务写入：`App` 官方默认值为 `live`，`LazyPull` 官方默认值为 `false`；`Callback`、`Description`、`Enabled` 分别用于状态回调、描述与启用状态。没有业务要求或调用方明确取值时，不要为了“看起来完整”而补默认值。
- 输出空间标识优先使用 `Id`。官方摘要还列出 `GbId`、`GbIp`、`GbPort`，但其精确语义和适用条件未在摘要中说明，依赖前先查官方定义。

## 关键边界

- 创建空间必须满足官方摘要列出的必填字段：`InProtocol`、`Name`、`OutProtocol`、`PlayDomain`、`PushDomain`、`Region`。`PushDomain` 被列为必填，同时官方说明其仅适用于 `rtmp` 接入空间；`gb28181` 空间不能仅凭该说明省略字段。
- 官方摘要中的属性均为标量 string/boolean，业务属性全部写在资源 `Properties` 下；不要按 API/SDK 字段名推断 ROS 嵌套结构。
- 官方摘要未声明该资源对其他 ROS 资源的强制创建依赖。同栈确需多个空间时，每个 `ALIYUN::VS::Group` 独立满足必填约束；协议、域名和地域取值不自动共享。
- `Enabled` 只表示空间是否启用；需要按环境选择“创建/跳过资源”时，应使用模板层条件机制，而不是把 `Enabled` 当作资源创建开关。

## 专题

- [视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)：字段能力、协议与域名条件、可选能力、输出语义和易错边界。
- [视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)：同栈创建或复用已有空间、外部依赖、字段写入取舍和资料核对边界。

## 核对入口

- [`ALIYUN::VS::Group` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)：核对字段必填性、类型、完整取值和输出语义。
- 未覆盖字段、版本差异或语义不明确时，使用 `ROS/GetResourceType` 查询目标资源 schema；证据不全时保留未知，不推断缺失约束。
