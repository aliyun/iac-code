# 挂载服务资源（ALIYUN::PrivateLink::VpcEndpointServiceAttachment）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页补充 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 的依赖顺序、版本与类型准入争议、输入/输出错位、排错顺序与重试；选型、必填与不可更新属性、后端类型、可用区条件、返回与输出写法以及内联/独立挂载选择见主入口。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)；既有独立挂载的迁移与既有资源保护见[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)。

## 何时采用

- 需要核对独立挂载与消费侧终端节点的先后关系，或判断是否显式声明 `DependsOn`。
- 中文资源表与其他版本摘要对 `ResourceType`、`ZoneId` 条件表述不一致，需要按证据边界分流。
- 出现参数绑定、字段层级或返回属性错位，需要定位是否误用了另一资源的输入或输出。
- 既有独立挂载要更换后端、可用区或目标服务，需要先区分挂载替换与服务、后端、消费侧处置。

## 依赖与顺序

- 顺序为终端节点服务→挂载资源→消费侧终端节点：先有终端节点服务和后端实例，再创建挂载；后端须位于服务所在地域并支持 PrivateLink，`ResourceId` 用参数或上游输出传入。
- 同栈新建服务时，`ServiceId` 用 `Fn::GetAtt` 读取已声明 `ALIYUN::PrivateLink::VpcEndpointService` 的 `ServiceId`；跨栈或已有服务时用参数传入并逐项核对调用方绑定。
- 终端节点与挂载资源仅各自引用同一服务时没有隐式先后；业务必须先挂载后连接时，在终端节点资源上显式 `DependsOn` 挂载资源，且 `DependsOn` 与 `Type`、`Properties` 平级。
- 跨账号或跨栈时，由提供方输出服务标识；服务端白名单、审批、后端能力与挂载完成状态另行确认。

## 类型准入与版本差异

- 官方中文资源表是主入口采用的结论；英文版与 ROS CDK 摘要另把 `ZoneId` 条件化为 ALB、NLB 或 GWLB 实例需提供，且 `gwlb` 仅出现在产品场景、消费侧 `EndpointType: GatewayLoadBalancer`、字段摘要或服务级 `ServiceResourceType` 等旁证。该差异是版本与证据边界，不是把 GWLB 加入本资源 `ResourceType` 的依据。采用前按目标 schema 核对；证据不足时保持未核实，不补写 `ZoneId`，也不改走消费侧 GWLBe 代替后端准入。
- 内联挂载的可用区字段在 `VpcEndpointService.Properties.Resource[].ZoneId`，与本资源顶层 `ZoneId` 层级不同；仅核对内联字段层级时读取[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。

## 输入与输出错位

- 输入参数错误时，逐个核对调用方明确绑定的参数名、本资源属性键与下游 `Ref`/`Fn::GetAtt` 目标；调用方为属性指定专用参数时只用该专用参数，未给定绑定不自行添加。
- 不要把服务级 `ServiceResourceType`、终端节点输入、内联 `Resource[]` 字段层级或另一资源的同义字段当成本资源输入。
- 出现类型或输出错误时，分别核对创建返回与只读查询各自支持的返回属性；不要把输入参数、`Ref` 资源、只读查询字段或另一资源返回当作本资源返回。

## 排错顺序与重试

1. 先定位错误层级：资源选型、属性绑定、创建前置还是返回引用；不要把另一资源的同义字段平移到本资源。
2. 输入参数错误时，逐项核对调用方明确绑定的参数名、本资源属性键与下游 `Ref`/`Fn::GetAtt` 目标；确认为另一资源字段后改回本资源属性，不用相近名称替代。
3. 创建或挂载失败时，先核对终端节点服务是否 `Active`、后端是否支持 PrivateLink 且与服务同地域、`ResourceType` 与 `ZoneId` 是否匹配；同一终端节点服务下不支持并发添加服务资源，多个挂载按顺序串行重试，不并发反复提交。删除与连接语义见[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)。
4. 返回错误时，只使用本资源的 `ResourceId`、`ServiceId`、`ResourceType` 三项返回属性；不要用 `Ref`、输入参数、只读查询字段或另一资源返回代替。
5. 官方资料或版本摘要冲突时，先按目标 schema 核对；证据不足保持未核实，不把 `gwlb` 写入 `ResourceType`，也不把控制台能力当成 ROS 行为。
6. 既有独立挂载要换后端、可用区或目标服务时，先读[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)，把挂载替换与服务、后端、消费侧处置分开。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)：必填与不可更新属性、`ResourceType` 取值、`ZoneId` 状态与返回清单。
- [英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)与 [VpcEndpointServiceAttachmentProps（ROS CDK）](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceAttachmentProps/)：`ZoneId` 条件与 `gwlb` 旁证，不作为 `ResourceType` 取值依据。
- [AttachResourceToVpcEndpointService API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-attachresourcetovpcendpointservice)：添加前服务须为 `Active`，同一终端节点服务下不支持并发添加服务资源。
- [什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)：自建服务场景列 NLB、CLB、ALB；场景说明不替代目标 schema 枚举。
- [ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：消费侧 `EndpointType` 与提供方挂载 `ResourceType` 分属不同资源。
