# 创建终端节点接入服务（使用方）

返回主入口：[私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

## 何时采用与依赖

从自己的 VPC（或经打通的本地数据中心）私网访问其他 VPC 发布的服务或已集成私网连接的阿里云服务、不想走公网时，创建 `ALIYUN::PrivateLink::VpcEndpoint`。系统在所选交换机中生成 ENI，客户端经终端节点私网地址/域名访问服务。依赖：使用方已有 VPC（`Properties.VpcId` 必填，不允许更新）、目标可用区内属于该 VPC 的交换机、控制 ENI 流量的安全组，以及提供方的服务 ID 或服务名称；跨账号时提供方须先授权本账号（见主入口）。提供方侧配置见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。字段与返回值以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)为准。

## 接入目标：ServiceId 还是 ServiceName

- `Properties.ServiceId` 与 `Properties.ServiceName` 恰好填写其一（官方 Schema：One of ServiceId and ServiceName is required），不同时填写；两者均不允许更新，更换接入目标需替换资源。按名称接入时，`ServiceName` 既可是共享自建服务场景下提供方发布的服务名称，也可是访问已集成私网连接的阿里云服务时的阿里云服务名称；后者阿里云即提供方，无需自建终端节点服务或挂载后端，场景分流见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- 同栈发布并接入：`ServiceId` 用 `Fn::GetAtt` 引用提供方的 `ServiceId` 返回值，也可读取 `ServiceName` 建立引用。
- 跨栈/跨账号：服务 ID 或名称用参数承接；先确认白名单已授权本账号，并明确连接是自动接受还是需人工审批（见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)）。只是新增本账号接入、提供方后端与可用区不变时，本侧创建终端节点即可，提供方不需要追加后端挂载；提供方侧分流见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。

最短局部示例：`"ServiceId": { "Fn::GetAtt": ["<EndpointServiceLogicalId>", "ServiceId"] }`。

## 访问阿里云服务：终端节点形态与访问控制

目标是已集成私网连接的阿里云服务时，阿里云即服务提供方：使用方在自己的 VPC 创建终端节点并指定阿里云服务名称即可，不需要提供方发布终端节点服务，也不需要挂载负载均衡后端（场景分流见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)）。本地数据中心客户端可先经组网产品与 VPC 建立网络连接，再经该终端节点访问云服务。访问控制手段随终端节点形态变化（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)）：

- 接口终端节点：可选设置终端节点策略与安全组，控制哪些客户端资源能经该终端节点访问阿里云服务。
- 反向终端节点：可选设置安全组，控制阿里云服务可访问的客户端资源范围。
- 网关型负载均衡终端节点 GWLBe：通过自定义 VPC 路由策略，控制哪些客户端资源能经 GWLBe 访问阿里云服务。
- 网关终端节点：**不依赖 PrivateLink**，仅支持访问有限的阿里云服务，创建时可选配置终端节点策略；它不经本产品的终端节点服务与挂载链路实现，也不要用本产品的 ROS 资源声明它，支持的云服务与配置方式按对应官方文档核对。

上述形态名称是产品侧说法，不是 `EndpointType` 的取值，本页不推断各形态对应的 ROS 类型与完整枚举。可接入的云服务、服务名称与地域支持以官方[集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)清单核对，不据本页推断清单内容。

## 可用区、交换机与 IP

- `Properties.Zone` 是对象列表（最多 10 个可用区，可更新），每项含 `ZoneId`、`VSwitchId`，可选 `Ip`；不得展平为字符串。交换机须属于 `VpcId` 指定的 VPC 且位于该项 `ZoneId` 对应可用区，静态核对归属一致性。
- 可用区按主入口的交集约束选择。高可用建议至少选择 2 个可用区下的交换机，并用终端节点域名访问服务：阿里云提供全托管可用性探测，实时探测各可用区 ENI IP，异常时删除解析记录、恢复后自动加回，实现故障切换（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。
- `Zone[].Ip`：如指定，必须是该交换机内可用的私网地址，不允许使用交换机的系统保留地址；不指定则由系统默认分配（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。
- `Properties.ZonePrivateIpAddressCount`：每可用区 ENI 可用私网 IP 数量，官方说明取 1，不允许更新。

最短局部片段（占位符仅示意嵌套，不是固定取值）：

```json
"Zone": [
  { "ZoneId": { "Ref": "<ZoneParam>" }, "VSwitchId": { "Ref": "<VSwitchParam>" } }
]
```

## 安全组与命名

- `Properties.SecurityGroupId`：安全组 ID 字符串列表（最多 10 个，可更新），关联终端节点 ENI、管控 VPC 到 ENI 的数据通信，不是单个字符串；安全组规则在安全组资源或控制台维护，是否放通业务流量由部署方核实。
- `Properties.EndpointName`：2–128 字符，以英文字母或汉字开头，可包含英文字母、汉字、数字、短划线（-）和下划线（_）；`Properties.EndpointDescription`：2–256 字符，不能以 `http://` 或 `https://` 开头；均可更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)）。
- `Properties.EndpointType`（不允许更新）：常见示例 `Interface`（接口终端节点，中文资源页当前对应服务资源类型 `slb`/CLB）；Schema 摘录暗示支持更多服务资源类型但不完整，完整枚举以官方资源定义为准，不把摘录当校验白名单。
- `Properties.ProtectedEnabled`：托管保护开关，仅 STS 调用方式下生效，不允许更新；其他调用模式不要写入，启用条件按官方文档确认。
- `Properties.Tags`：对象列表（`Key`/`Value`），最多 20 个；不把凭据写入模板或标签。

## 返回值与客户端访问

`Fn::GetAtt` 可读 `EndpointId`、`EndpointDomain`、`ZoneDomains`（消费侧域名，客户端接入配置据此构造）；官方 Schema 快照另含 `Arn`、`Bandwidth`、`EndpointName`、`ServiceId`、`ServiceName`、`VpcId`。所需返回值未确认时查目标官方 Schema，不臆造属性名。

## 连接不通时的排查顺序

按顺序核对：白名单是否已授权本账号 → 连接请求是否已被接受（自动或人工审批）→ 终端节点可用区是否与服务资源有交集 → 安全组入方向规则是否放行。这些运行时状态无法从模板推断；交换机 IP 余量、地域/可用区支持与实际连通性由部署方另行验证。

## 易错边界

- `Zone`、`SecurityGroupId` 是列表，`Zone` 项是对象；不得展平为字符串或写错嵌套层级。
- ROS 属性与 OpenAPI（如 `CreateVpcEndpoint`）参数形态不同，字段拼写与枚举以官方 ROS Schema 为准。
- 按名称接入、单可用区单 ENI、单账号授权等是场景选择，不是产品全局限制，不要推广为通用约束。
