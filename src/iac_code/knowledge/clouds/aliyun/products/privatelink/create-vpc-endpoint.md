# 创建终端节点接入（ALIYUN::PrivateLink::VpcEndpoint）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

`ALIYUN::PrivateLink::VpcEndpoint` 由服务使用方声明，在自己 VPC 内创建终端节点并关联提供方的终端节点服务。PrivateLink 在选定可用区的交换机上生成托管 ENI；客户端访问终端节点返回的域名，而不是直接访问提供方后端地址。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。

本页覆盖创建时的结构与依赖；已创建终端节点的可用区、交换机或指定私网 IP 迁移，见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。

## 何时采用

- 使用方 VPC 或经由该 VPC 连接的本地数据中心需要私网访问另一个 VPC 或账号发布的服务，且希望避免公网暴露和额外网络打通。
- 接入对象决定服务名称来源：访问已集成私网连接的阿里云服务时，用 `ServiceName` 指定官方清单公布的阿里云服务名称，同样只声明本资源；接入自建共享服务时使用提供方给出的 `ServiceId` 或 `ServiceName`。分支判断见[按接入对象判断是否发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md)。
- 使用方已有可用 VPC、VSwitch 与安全组，并按接入对象取得对应服务标识。
- 仅发布服务而不消费时，不需要创建本资源；提供方操作见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)和[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- 常见接口终端节点使用 `EndpointType: Interface`，可接入 CLB、ALB 或 NLB；当前 schema 还定义 `GatewayLoadBalancer` 与受准入限制的 `Reverse`，完整语义和可用条件以目标 schema 为准。

## 依赖与前置

- 接入自建共享服务时，服务已发布、账号在白名单、连接已被接受等前提由提供方保证（核对见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)），模板无法替代。接入阿里云服务时，集成范围与申请、授权等前提按官方[集成清单](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)与该服务的接入文档核对。
- 使用方 VPC、交换机、安全组已存在，ID 用参数传入；本资源不创建这些网络对象。
- 同地域接入时，发往终端节点 ENI 的流量会转发到提供方相同可用区的服务资源。所选 `ZoneId` 应与服务后端可用区有交集，`VSwitchId` 必须属于该可用区且位于 `VpcId` 所指 VPC。同可用区就近解析另由服务侧 `ZoneAffinityEnabled` 控制（默认 `false`，可原地更新），与交集是独立条件；多可用区解析不符预期时按[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)的顺序处理。
- 服务关联目标二选一：同栈创建时用 `Fn::GetAtt` 引用终端节点服务的 `ServiceId` 或 `ServiceName`；跨栈或跨账号时用参数传入并引用；接入阿里云服务时取官方清单公布的服务名称，不要在创建前臆造取值。

## 会改变配置结论的属性与输入映射

- `VpcId`：终端节点所属 VPC，必填且创建后不可更新。
- `ServiceId` / `ServiceName`：关联的终端节点服务 ID 或名称，二选一必填，创建后均不可更新；两者都省略或同时填写都不是有效关联。
- `Zone`：可用区对象列表，最多 10 个。项内字段为 `ZoneId`、`VSwitchId` 与可选 `Ip`，均不是资源顶层属性。实际建立某可用区接入时成对提供 `ZoneId` 与 `VSwitchId`；`Ip` 指定该交换机内可用私网地址，需要自动分配时不填写。官方把 `Zone` 列表标注为允许更新，但项内三字段创建后不可更新；列表级更新覆盖成员调整，不等于可原地改写既有条目，迁移判断与复核清单见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- `SecurityGroupId`：终端节点 ENI 关联的安全组 ID 列表，最多 10 个，管控 VPC 到 ENI 的数据通信；单个安全组也写成单元素列表，且安全组应属于使用方 VPC。
- **参数类型映射**：把终端节点属性外部化为模板参数时，先按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)核对属性层级与类型：`String` 属性（如 `EndpointName`、`ServiceId`）用 `String` 参数，`Number` 用 `Number`，`Boolean` 用 `Boolean`，`List`/对象（如 `SecurityGroupId`、`Zone`）用 `Json`。不要把 `ALIYUN::PrivateLink::VpcEndpointService` 或 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 的同名字段、层级或类型照搬到终端节点，也不要为同一终端节点属性重复建参数。栈参数必填以省略 `Default` 表达：创建资源栈时未传入参数值，ROS 先检查 `Default`，未定义默认值则报错；不要为此再补 `Required: true`，官方参数语法把它标注为仅前端体现效果、不影响参数验证，复核必填性时只以 `Default` 为判据（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。栈参数必填与资源属性表的“必须”列是两层判断。
- `EndpointType`：选择终端类型。`Interface` 用于 CLB、ALB、NLB；`GatewayLoadBalancer` 用于 GWLB；`Reverse` 受准入限制。完整取值与准入条件以官方资源定义为准。这是消费侧终端节点能力，不证明提供方 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 的 `ResourceType` 接受 GWLB；提供方挂载准入见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- `ZonePrivateIpAddressCount`：每个可用区 ENI 私网 IP 的数量，写在 `Properties` 顶层，不是 `Zone` 列表项字段。官方属性表将其标为可选，唯一取值是 `1`，并标注该属性不允许更新；因此不能在创建后调大或调小，也不能把它当作增加地址、原地扩缩容或多地址改造的开关。方案未明确要求固定该值时，不为这个唯一可选值额外声明属性或参数；需要显式固定为 `1` 时才设置。单个可用区需要多个私网地址时，先在[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)或其他官方 PrivateLink 文档另行核对已证实方案，不用该字段臆造容量。`Zone` 列表项的 `Ip` 只是指定该可用区内的具体地址，两者不是同一类配置；指定 IP 的迁移边界见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- `EndpointName` 长度为 2~128 字符；`EndpointDescription` 长度为 2~256 字符且不能以 `http://` 或 `https://` 开头。`ProtectedEnabled` Boolean，默认 `false`，创建后不可更新，仅在 STS 调用方式下生效；取 `true` 开启托管保护，此后只有创建该终端节点的用户能通过 STS 修改或删除。需求未明确时不设置；既有终端节点写操作被拒的分支见[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)。

`Fn::GetAtt` 可获取 `EndpointId`、`EndpointDomain`、`ZoneDomains`、`EndpointName`、`VpcId`、`ServiceId`、`ServiceName`、`Bandwidth`、`Arn`。客户端通常使用 `EndpointDomain` 或 `ZoneDomains`，域名说明见[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。

## 容易踩什么坑

- 资源类型必须使用 `ALIYUN::PrivateLink::VpcEndpoint`；不要因终端节点位于 VPC 内改写为 `ALIYUN::VPC::VpcEndpoint`。
- 把 `ZoneId` / `VSwitchId` 写成资源顶层属性，把 `ZonePrivateIpAddressCount` 写进 `Zone` 列表项，或把它当作创建后可调大的数量参数，均与 schema 或更新边界不符。
- 把 `Zone` 列表“允许更新”误读为项内字段可原地改写，直接改写既有条目；判断与处理见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- `ServiceId` 与 `ServiceName` 只选择一个；同时填写会使接入契约不明确。
- `SecurityGroupId` 是列表，不是单个字符串；该安全组管理使用方 VPC 到终端节点 ENI 的流量，不管理提供方后端安全组。
- **栈输入映射错位**：把服务侧或挂载侧同名字段、层级或类型照搬成终端节点参数，或为同一终端节点属性重复建参数；正确映射与必填表达见上文“参数类型映射”。
- 修改或删除既有终端节点被拒时，先分清调用方式、`ProtectedEnabled` 与创建者身份，勿改安全组或默认重建，见[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)。
- 结构校验通过不代表连接可用：白名单、审批、可用区对应、后端能力与实际连通性需部署方确认。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：`ZonePrivateIpAddressCount` 为可选属性，每个可用区 ENI 私网 IP 数量仅取 `1`，且不允许更新；[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：`String`/`Number`/`Boolean`/`Json` 参数类型、`NoEcho`；未传值时由 `Default` 决定使用默认值还是报错（必填判据），`Required` 仅前端体现、不影响参数验证。
- [VpcEndpointProps（ROS CDK）](https://cdk.alibabacloud.com/csharp/ROS-CDK-privatelink/Structs/VpcEndpointProps/)。
- [私网连接工作原理](https://help.aliyun.com/zh/privatelink/working-principle)、[官方消费侧模板示例](https://github.com/aliyun/ros-templates/blob/master/resources/privatelink/vpc-endpoint.yml)。
