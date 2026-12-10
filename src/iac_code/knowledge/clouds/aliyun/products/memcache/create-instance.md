# 创建实例并选择规格与网络

本专题面向在 ROS 模板中新建 `ALIYUN::Memcache::Instance` 的场景，说明何时创建、依赖什么、如何选择规格与网络、哪些可选配置会改变费用或安全边界，以及容易混淆的类型。字段事实以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539)为准；摘录截断处不推断为完整校验规则。

## 何时采用

- 工作负载需要内存级 Key-Value 缓存、客户端兼容 Memcached 协议，且现有实例不能满足容量、网络或隔离要求时，创建新实例。
- 既有实例已满足需求，本次只需要调整来源 IP 或白名单分组时，复用实例 ID 并转入[配置实例 IP 白名单](knowledge://clouds/aliyun/products/memcache/configure-whitelist.md)，不要为了白名单而新建实例。
- 实例输出 `InstanceId` 用于白名单等配套资源依赖；`ConnectionDomain` 与 `Port` 用于客户端连接。

## 依赖与网络选择

- `ALIYUN::Memcache::Instance` 自身没有必须先声明的其他 ROS 资源；`VpcId`、`VSwitchId` 承载 VPC 与交换机 ID，可来自调用方参数或已规划好的既有资源。是否在同一个栈中创建网络资源由网络治理决定，不属于本资源类型自身的依赖。
- `NetworkType` 取 `CLASSIC` 或 `VPC`，默认 `CLASSIC`。目标环境是 VPC 时必须显式写 `VPC`，并核对 `VpcId`、`VSwitchId` 在当前资源定义中的必填关系；经典网络与 VPC 的完整联动未在官方摘录中给出，使用前以资源定义或 ROS `GetResourceType` 为准。
- `ZoneId` 指定实例主可用区，可调用 `DescribeZones` 查询可用区。不要从资源名推断跨可用区或高可用能力，需以当前产品文档与实例规格说明核对。
- 需要固定内网地址时使用 `PrivateIpAddress`；官方说明要求其位于所属网段的 CIDR 块内，完整约束在摘录中截断，写入前先核对资源定义。
- `ResourceGroupId` 用于指定资源组；未要求改变归属时不要主动填写。

## 规格与计费决策

- `Capacity` 是以 MB 为单位的容量，`InstanceClass` 是命名实例规格；官方属性说明要求两者至少传其一，但该句的适用条件在摘录中截断。按机型或性能交付时用 `InstanceClass`，只按容量交付时用 `Capacity`，不要同时随意填写两个来源不一致的规格信息。
- `ChargeType` 官方文档枚举为 `PrePaid`（包年包月）与 `PostPaid`（按量付费），默认 `PostPaid`。当前 Schema 还接受 `Prepaid`、`PayAsYouGo` 等历史别名；这些只是常见示例，完整枚举以 `GetResourceType` 为准，生成模板时优先使用文档枚举值。
- `Period` 是订阅时长（月），官方取值为 1–9、12、24、36、60；其可用与必填条件在官方摘录中截断。用于包年包月前先查资源定义；按量付费场景不要主动补齐订阅时长。
- `AutoRenew` 取 `true` 或 `false`，默认 `false`；设为 `true` 时必须提供 `AutoRenewPeriod`，取值为 1、2、3、6、12 个月。自动续费会影响后续费用，只按用户明确要求设置。
- `AutoUseCoupon` 默认 `false`，`CouponNo` 默认 `default`；仅在用户明确要求控制优惠券和费用归属时填写。
- `InstanceName` 常见约束为 2–80 个字符、以大写或小写字母或中文开头，后续规则摘录截断，完整校验以资源定义为准。

## 访问与扩展配置

- `Password` 需 8–32 个字符且至少包含三类字符；完整字符类型清单摘录截断，生成前核对官方资源定义，不要自行补枚举。
- `VpcPasswordFree` 控制 VPC 内免密访问，`true` 开启、`false` 关闭；开启会改变访问安全边界，只在用户明确要求时设置。
- `Config` 是 JSON 字符串格式的实例参数配置，不是配置对象；具体参数项与取值以官方参数设置说明为准。
- `BackupPolicy` 是备份策略配置对象，子字段与完整路径未在摘录中展开；不要凭 API 或 SDK 参数推断 ROS 嵌套结构。

## 输出与易错边界

- 可用 `Fn::GetAtt` 输出 `ConnectionDomain`、`Port`、`InstanceId`、`InstanceName`、`QPS`。连接地址、端口和 QPS 只能从实例资源获取，白名单资源没有这些输出。
- 类型不要混淆：`Capacity` 是 integer，`VpcPasswordFree` 是 boolean；`NetworkType`、`ChargeType`、`Period`、`AutoRenew`、`AutoRenewPeriod` 是 string（如 `"true"`、`"12"`）。
- `Config` 与 `BackupPolicy` 的类型也不同：前者是 JSON 字符串，后者是 map 配置对象。
- 官方摘录不完整的 `Password` 字符类型、`InstanceName` 后续规则、`PrivateIpAddress` 完整 CIDR 约束、`BackupPolicy` 子字段、VPC 字段联动，均应在使用前查询官方资源定义或 `GetResourceType`，无法确认时明确说明，不写入臆测值。
- 模板生成或离线校验通过不代表库存、可用区容量、权限、费用或实例运行健康已验证；这些属于部署后的外部状态。

## 官方来源

- `ALIYUN::Memcache::Instance` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539
- 云数据库 Memcache 版产品指南：https://help.aliyun.com/zh/memcache/
