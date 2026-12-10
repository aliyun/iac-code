# 创建终端节点接入

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

`ALIYUN::PrivateLink::VpcEndpoint` 用于服务使用方在自身 VPC 内创建接口终端节点，关联提供方发布的终端节点服务，并在所选可用区的交换机内生成 ENI。本页聚焦接口终端节点；完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint) 为准，操作背景见[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)。

## 何时采用

- 使用方要在自己 VPC 内私网访问提供方发布的服务，不经公网、不打通对端网络。
- 已取得同栈服务的 `ServiceId`/`ServiceName`，或外部服务的 ID/名称。
- 使用方 VPC、可用区交换机与安全组已准备就绪；提供方与使用方可同账号或跨账号。

只是发布服务或挂载后端时不声明本资源，见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。

## 服务关联与依赖

- `VpcId` 是唯一必填属性，指向使用方已有 VPC，创建后不可更新。
- `ServiceId` 与 `ServiceName` 在 schema 中各自可选，但关联服务时按接入契约二选一、不同时填写，且创建后均不可更新。同栈用 `Fn::GetAtt` 取提供方资源输出；跨栈或已有服务用参数传入，不要在创建前写死服务名称。
- 跨账号接入必须先满足提供方 `User` 白名单与 `AutoAcceptEnabled` 审批策略；仅创建终端节点不代表访问已成功。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- 若同栈后端通过 Attachment 挂载且要求先挂载再接入，终端节点需显式 `DependsOn` 挂载资源；写法见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。

## 可用区与安全组

- `Zone` 是 `Properties` 下的对象列表，最多 10 个可用区；本资源没有顶层 `ZoneId` 或 `VSwitchId`。建立某可用区接入时，在列表项内成对提供 `ZoneId` 与 `VSwitchId`：

```json
{"Zone":[{"ZoneId":"<可用区ID>","VSwitchId":"<交换机ID>"}]}
```

- `ZoneId` 必须在终端节点服务提供服务的可用区内选择，并与所选交换机所属可用区一致；`VSwitchId` 必须位于 `VpcId` 所指 VPC。高可用建议至少选择两个可用区下的交换机。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)与[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)。
- `Ip` 可选；指定时必须是该交换机内可用的私网地址，需要自动分配地址时不填写。
- `SecurityGroupId` 是安全组 ID 列表，最多 10 个；单个安全组也写成单元素列表。安全组属于使用方 VPC，管控 VPC 到终端节点 ENI 的数据通信。创建后可增删安全组，但需至少保留一个。依据[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)。

## 字段决策与输出

- `EndpointType` 摘录列出 `Interface`（接口终端节点，其后端可包含 ALB、CLB 等，摘录截断）；`ZonePrivateIpAddressCount` 摘录写明设为 `1`。二者均为 `Properties` 顶层可选属性，完整取值见 schema；仅在需求明确时写入，不要为默认值主动补齐。
- `ProtectedEnabled` 仅在 STS 调用方式下生效；是否启用取决于调用模式与安全要求，语义见官方 schema。
- `EndpointName` 长度 2~128 个字符，以英文字母或汉字开头；完整字符构成在摘录中截断，以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint) 为准。`EndpointDescription` 长度 2~256 个字符，不能以 `http://` 或 `https://` 开头。
- `Fn::GetAtt` 可取 `EndpointId`、`EndpointDomain`、`ZoneDomains`、`EndpointName`、`VpcId`、`ServiceId`、`ServiceName`、`Bandwidth`、`Arn`。客户端通常使用 `EndpointDomain` 或 `ZoneDomains`；`Bandwidth` 是该连接的实际带宽。
- `Tags` 最多 20 项，用 `Key`/`Value` 表达业务标签；不要把凭据写入标签或描述。

## 容易踩的坑

- 终端节点类型是 `ALIYUN::PrivateLink::VpcEndpoint`，不要因终端节点位于 VPC 内写成 `ALIYUN::VPC::VpcEndpoint` 或混用其他命名空间。
- 不要把 `ZoneId`、`VSwitchId` 写成终端节点顶层属性；它们是 `Zone` 列表项字段。
- 不要同时填写 `ServiceId` 与 `ServiceName`，也不要在服务尚未发布前臆造其名称。
- 可用区交集、交换机归属、IP 余量与安全组规则需在参数层面自洽；模板结构校验不验证这些运行条件。
