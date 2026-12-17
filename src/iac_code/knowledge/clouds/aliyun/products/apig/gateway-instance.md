# 创建与连接网关实例

返回[云原生API网关（APIG）产品入口](knowledge://clouds/aliyun/products/apig/apig.md)。

## 创建还是复用

`ALIYUN::APIG::Gateway` 用于创建云原生API网关实例。需要由当前 ROS 栈创建并管理网关时采用；如果服务或插件只需接入已有网关，直接复用已有 `GatewayId`，避免额外创建实例。

同栈创建时，下游 `ALIYUN::APIG::Service.Properties.GatewayId` 或 `ALIYUN::APIG::Plugin.Properties.GatewayId` 可通过 `Fn::GetAtt` 引用网关资源的 `GatewayId` 输出，从而明确取值来源并建立创建依赖。网关创建成功不代表后端服务或插件已经配置，它们仍需按需单独声明。[Gateway 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-gateway)

## 创建时的必填属性

新建实例须在 `Properties` 下提供五个必填属性：`GatewayName`（网关名称）、`PaymentType`（付费类型）、`Spec`（实例规格）、`ZoneConfig`（可用区配置）和 `NetworkAccessConfig`（网络访问配置）。具体计费选项、规格及组合应从官方定义或当前 `GetResourceType` schema 获取，不把局部示例当作永久白名单。

`Properties.ZoneConfig` 是 map，不是单个可用区字符串，其中 `ZoneConfig.SelectOption` 必填。可用区与交换机字段须按官方嵌套路径填写，不把 `ZoneId`、`VSwitchId` 直接平铺到 `Properties`；自动或自定义选择的取值及组合条件以当前官方定义为准。

## 网络与日志决策

网络配置应与目标访问路径一起选择：

- 顶层 `Properties.Vpc`、`Properties.VSwitch` 均为可选 map，并非每个网关都必须显式传入。配置 `Vpc` 时，`Vpc.VpcId` 必填；配置 `VSwitch` 时，`VSwitch.VSwitchId` 必填。不要将这些嵌套字段写成顶层字符串。
- `Properties.NetworkAccessConfig.Type` 必填，按部署方确认的访问范围取 `Internet`（公网）、`Intranet`（私网）或 `InternetAndIntranet`（公网和私网）。未确认访问范围时先确认需求，再选值。对应网络约束以官方定义为准，部署后再确认目标环境连通性。
- 需要 SLS 日志时，在 `Properties.LogConfig` 下按嵌套结构配置；`LogConfig.Sls.Enable` 控制是否开通日志，不能用网关名称或网络配置代替日志决策。

完整嵌套字段、可选值和更新行为见[Gateway 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-gateway)。模板校验通过也不能证明目标环境的库存、权限、网络连通性或运行时健康。
