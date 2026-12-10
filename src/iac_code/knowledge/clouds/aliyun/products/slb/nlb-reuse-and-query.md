# 查询与复用已有 NLB 实例

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 实例已由控制台或其他栈创建，本栈只需要它的网络与地址信息（例如把新建服务器组挂到既有实例，或把实例的 `VpcId` 传给其他资源）：用 `DATASOURCE::NLB::LoadBalancer` 查询，不要重复创建实例。
- 实例与监听、后端在同一栈内交付并统一管理生命周期：改用 `ALIYUN::NLB::LoadBalancer` 同栈创建，直接对其用 `Fn::GetAtt` 取属性，无需数据源查询，见 [NLB 实例与网络规划](knowledge://clouds/aliyun/products/slb/nlb-instance-and-network.md)。

## 依赖与前提

- 查询用 `LoadBalancerId`（string）定位实例，ID 由调用方参数传入。该属性在资源 schema 中标注为可选，其他部署模式的必选组合按官方资源定义核对（[DATASOURCE::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)）。
- 目标实例须已存在且属于当前账号与地域。数据源只读取属性，不创建、不修改实例，实例的变更与删除由创建方负责。
- `RefreshOptions` 控制栈更新时数据源的刷新策略，schema `AllowedValues` 为 `Always`、`Never`；描述摘录不完整，取值语义与默认值以官方资源定义为准。依赖实例最新状态时先确认刷新策略再取属性。

## 可引用的输出

用 `Fn::GetAtt` 取属性，按用途选择：

- 网络与接入：`VpcId`（判断后端是否同 VPC）、`DNSName`（接入域名）、`AddressType` 与 `AddressIpVersion`（公网/私网、IPv4/双栈）、`ZoneMappings`（可用区与交换机）。
- 运行与排查：`LoadBalancerStatus`、`LoadBalancerBusinessStatus`、`OperationLocks`（锁定原因）、`SecurityGroupIds`、`CrossZoneEnabled`、`DeletionProtectionConfig`、`ModificationProtectionConfig`。

其余输出与完整定义见官方资源文档。取值写法：

```json
{ "Fn::GetAtt": ["<数据源逻辑 ID>", "VpcId"] }
```

## 条件化复用

按分支选择是否查询时，用参数配合 `Fn::Equals` 声明条件，控制数据源资源是否创建；引用查询结果的栈输出应启用同一条件，与资源生命周期保持一致。条件与引用写法见 [ROS 模板](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 数据源输出反映查询时刻的实例状态，实例侧后续变更不会自动回写到已完成的栈；跨栈复用时先确认变更与删除顺序。
- 计费、删除保护、修改保护等属性在数据源中只可读，不能通过它调整实例配置。
- 栈内其他资源应引用查询输出的 `VpcId` 等属性，不要另行硬编码，避免与实例实际网络不一致。
- 数据源查询不到实例时先确认实例存在且 ID 正确，不要改用创建资源兜底。
- 输出属性名以官方定义为准，不要凭记忆推断未列出的属性；字段是否存在、是否必填以目标环境 schema 为准，核对顺序见 [核对 NLB 字段范围与 schema](knowledge://clouds/aliyun/products/slb/nlb-schema-ranges.md)。
