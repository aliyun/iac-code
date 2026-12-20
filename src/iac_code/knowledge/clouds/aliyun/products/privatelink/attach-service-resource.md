# 挂载服务资源（ALIYUN::PrivateLink::VpcEndpointServiceAttachment）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

`ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 由服务提供方使用，把一个已经存在的后端服务资源挂载到终端节点服务。它只管理挂载关系，不创建后端实例，也不替代 `ALIYUN::PrivateLink::VpcEndpointService`。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)。

## 何时采用

- 服务已存在需新增后端，或创建服务时后端尚未确定、需要分步分权管理；挂载关系独立生命周期，便于单独替换或删除某一后端的挂载。内联还是独立挂载按主入口的后端确定时机与生命周期判断；选择内联时按[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)的 `Resource` 列表项字段声明，同一后端只选一种方式。

## 后端类型准入与证据边界

先形成可检查结论，再写模板：

1. 确认操作方是服务提供方，目标资源是 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`，不是消费侧终端节点、服务级字段或内联 `Resource`。
2. 读取目标官方 ROS 资源定义；摘录或样例只列出部分取值时按常见示例处理，并回查官方完整定义。
3. 当前已核对的中文属性表把 `ResourceType` 列为 String、必填、创建后不可更新，取值列出 `slb`/`alb`/`nlb`；`gwlb` 只有目标定义枚举或等效官方挂载说明证实才可写入。
4. 若仍缺 GWLB 证据，停手或改选已证实的 CLB、ALB、NLB；不要把同一失败当成暂时性错误重试，也不要用补写 `ZoneId` 或改走消费侧 GWLBe 代替后端准入。

按下表核对业务后端与 `ResourceType` 的对应关系；本表是查询入口，不是校验白名单，目标版本另有取值时以目标 schema 为准：

| 业务后端 | 已核对取值 | 独立挂载判断 |
| --- | --- | --- |
| CLB | `slb` | 官方已列出；再核对实例、地域与目标 schema 条件 |
| ALB | `alb` | 官方已列出；同时按目标 schema 核对 `ZoneId` |
| NLB | `nlb` | 官方已列出；同时按目标 schema 核对 `ZoneId` |
| GWLB | 未列出 | 缺官方挂载依据时不写入模板；先补依据或改选已证实后端 |

- 不要把这些信号当作提供方挂载准入：PrivateLink 概述自建服务场景列 NLB、CLB、ALB；官方英文定义在 `ZoneId` 条件中提到 GWLB；消费侧 `ALIYUN::PrivateLink::VpcEndpoint` 的 `EndpointType: GatewayLoadBalancer`；CDK 或字段摘要出现 `gwlb`；服务级 `ServiceResourceType` 示例。它们分别是场景说明、可用区条件、消费侧能力、代码接口或服务级字段，不替代 Attachment 的 `ResourceType` 枚举。
- 目标资源版本与上述文档不一致时，以目标版本为准；新增后端类型仍需官方挂载依据，不能靠推断补齐。
- 官方页面或 schema 查询失败只说明未取得证据，不是新增取值的依据；先用已核对的本地事实，仍缺证据则停手或改选已证实后端，不用重复网络重试代替证据核对。

## 依赖与顺序

- 先有终端节点服务，再创建挂载。同栈内 `ServiceId` 用 `Fn::GetAtt` 获取已声明服务的 `ServiceId`；跨栈或已有服务时用参数传入并引用。
- `ResourceId` 指向已有后端实例，本资源不会创建该实例。后端需位于终端节点服务所在地域并支持 PrivateLink，实例 ID 用参数传入。
- 依赖顺序为“终端节点服务 → 挂载资源 → 消费侧终端节点”。同栈内终端节点与挂载资源各自引用服务时没有隐式先后；若必须“先挂载、后连接”，在终端节点资源上显式 `DependsOn` 挂载资源，`DependsOn` 与 `Type`、`Properties` 平级。
- 跨栈场景由参数传入 `ServiceId`；服务端白名单、后端能力与挂载完成状态需另行确认。

## 会改变配置结论的属性

- `ServiceId`：目标终端节点服务 ID，必填，创建后不可更新。
- `ResourceId`：已有服务资源 ID，必填，创建后不可更新。
- `ResourceType`：后端实例类型，必填，创建后不可更新；取值与准入判断见上表，不要因消费侧能力、`ZoneId` 条件或 CDK 字段出现而改写。
- `ZoneId`：服务资源所在可用区，创建后不可更新。已核对的中文 ROS 属性表将其列为可选；官方英文资源定义与 [ROS CDK 定义](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceAttachmentProps/)都说明 ALB、NLB 或 GWLB 实例需提供，但这类条件只回答可用区输入，不证明 `gwlb` 是 `ResourceType` 的允许取值。若目标官方 schema 版本另有差异，先按目标版本核对。内联挂载时可用区路径不同，应改用 `VpcEndpointService.Properties.Resource[].ZoneId`。

`Fn::GetAtt` 可获取 `ServiceId`、`ResourceId`、`ResourceType`，用于核对或传递挂载结果，不代表后端实例本身已经创建。

## 模板输入与输出引用

- 外部化 `ServiceId`、`ResourceId`、`ResourceType` 时，逐项核对调用方明确绑定的参数名、属性键与下游引用；`Ref` 指向该属性专用参数，同栈新建服务用服务资源返回。不要把服务级 `ServiceResourceType`、终端节点输入、内联 `Resource[]` 字段层级或另一资源的同义字段当成本资源输入。
- 属性名与参数名分开核对：本资源服务 ID 属性为 `ServiceId`，不要因其他接口、CDK 或资源使用带前缀的同义字段而改写 `Properties` 键；未指定参数名时可用资源逻辑 ID 与属性原名拼接，并回读每个 `Ref` 目标。
- 按官方属性类型设置 `Parameters.Type`；本资源已核对的三个必填属性均为 `String`，受限取值的 `AllowedValues` 元素保持 JSON 字符串字面量。无默认值的必填输入用省略 `Default` 表达，不补写 `Required: true`；`Required` 仅前端体现，不影响参数验证。
- 输出挂载结果只读本资源 `Fn::GetAtt` 返回属性，不用输入参数、`Ref` 资源名、只读查询字段或其他资源的返回字段代替；创建返回与只读查询清单分别核对。

## 容易踩什么坑

- 同一后端资源既写在内联 `Resource` 列表又声明 Attachment，导致重复挂载与配置漂移。
- 挂载 ALB 或 NLB 时漏写目标 schema 要求的 `ZoneId`，或把独立挂载的 `ZoneId` 写到错误层级，都会破坏目标结构。
- 把消费侧 `EndpointType: GatewayLoadBalancer`、产品概览 GWLBe 场景、官方英文定义或 CDK 的 `ZoneId` GWLB 条件、服务级 `ServiceResourceType` 示例当作提供方挂载准入，从而在 `ResourceType` 写入未证实的 `gwlb`。
- 必填属性创建后不可更新；变更挂载目标、后端实例或后端类型应按替换处理，不能原地改写。
- 挂载成功只说明后端已加入服务，不代表白名单、审批、后端健康、可用区匹配或终端节点连接已经可用。
- 把“无默认值必填参数”补写成 `Required: true`，把属性名改成其他资源的同义字段，或让参数名、属性键与 `Ref` 目标彼此错位，造成输入参数或引用错误。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)：`ResourceType` 必填且创建后不可更新，取值列出 `slb`、`alb`、`nlb`；英文资源描述注明 ALB、NLB 或 GWLB 实例需提供 `ZoneId`，该条件不构成 `ResourceType` 取值证据。
- [什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)：自建服务场景列 NLB、CLB、ALB；GWLBe 相关说明是接入/消费侧能力，不构成提供方挂载枚举。
- [ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：消费侧 `EndpointType` 与提供方挂载 `ResourceType` 分属不同资源。
- [VpcEndpointServiceAttachmentProps（ROS CDK）](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceAttachmentProps/)：`ZoneId` 的字段层级与条件；该说明不作为 `ResourceType` 取值依据。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：未传参数且无 `Default` 时报错；`Required` 仅前端体现、不影响参数验证，`AllowedValues` 按参数类型核对。
