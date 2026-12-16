# 挂载服务资源（ALIYUN::PrivateLink::VpcEndpointServiceAttachment）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

`ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 由服务提供方使用，把一个已经存在的后端服务资源挂载到终端节点服务。它只管理挂载关系，不创建后端实例，也不替代 `ALIYUN::PrivateLink::VpcEndpointService`。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)。

## 何时采用

- 服务已存在需新增后端，或创建服务时后端尚未确定、需要分步分权管理；挂载关系独立生命周期，便于单独替换或删除某一后端的挂载。内联还是独立挂载按主入口的后端确定时机与生命周期判断；选择内联时按[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)的 `Resource` 列表项字段声明，同一后端只选一种方式。

## 依赖与顺序

- 先有终端节点服务，再创建挂载。同栈内 `ServiceId` 用 `Fn::GetAtt` 获取已声明服务的 `ServiceId`；跨栈或已有服务时用参数传入并引用。
- `ResourceId` 指向已有后端实例，本资源不会创建该实例。后端需位于终端节点服务所在地域并支持 PrivateLink，实例 ID 用参数传入。
- 依赖顺序为“终端节点服务 → 挂载资源 → 消费侧终端节点”。同栈内终端节点与挂载资源各自引用服务时没有隐式先后；若必须“先挂载、后连接”，在终端节点资源上显式 `DependsOn` 挂载资源，`DependsOn` 与 `Type`、`Properties` 平级。
- 跨栈场景由参数传入 `ServiceId`；服务端白名单、后端能力与挂载完成状态需另行确认。

## 会改变配置结论的属性

- `ServiceId`：目标终端节点服务 ID，必填，创建后不可更新。
- `ResourceId`：已有服务资源 ID，必填，创建后不可更新。
- `ResourceType`：后端实例类型，必填，创建后不可更新。常见示例为 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB）、`gwlb`（GWLB）；完整取值与后端组合以目标 schema 为准。
- `ZoneId`：服务资源所在可用区。在 [ROS CDK 定义](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceAttachmentProps/)中位于本资源 `Properties` 顶层，挂载 ALB、NLB 或 GWLB 时必须提供，挂载 CLB 时可选；该字段创建后不可更新。若目标官方 schema 对该字段另有版本差异，先按目标 schema 核对。内联挂载时可用区路径不同，应改用 `VpcEndpointService.Properties.Resource[].ZoneId`。

`Fn::GetAtt` 可获取 `ServiceId`、`ResourceId`、`ResourceType`，用于核对或传递挂载结果，不代表后端实例本身已经创建。

## 容易踩什么坑

- 同一后端资源既写在内联 `Resource` 列表又声明 Attachment，导致重复挂载与配置漂移。
- 后端为 ALB、NLB 或 GWLB 时漏写 `ZoneId`，或把独立挂载的 `ZoneId` 写到错误层级，都会破坏目标结构。
- 必填属性创建后不可更新；变更挂载目标、后端实例或后端类型应按替换处理，不能原地改写。
- 挂载成功只说明后端已加入服务，不代表白名单、审批、后端健康、可用区匹配或终端节点连接已经可用。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)。
- [VpcEndpointServiceAttachmentProps（ROS CDK）](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceAttachmentProps/)。
