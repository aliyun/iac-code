# 核对终端节点服务的输入与返回

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页用于发布自建服务时核对 `ALIYUN::PrivateLink::VpcEndpointService` 的创建输入、挂载输入、消费侧输入和返回属性。是否应该发布服务先按[接入对象选型](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md)判断；服务发布策略与后端限制见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。

## 何时采用

- 创建或配置终端节点服务，需要把业务输入映射到 `Properties`，或把服务标识传给下游。
- 出现输入参数、类型、必填性或输出属性错误时，先定位目标资源与属性路径，再调整输入；不要先套用另一资源的字段。

## 字段约束的来源边界

- **本地专题与官方 schema**：服务创建的属性层级、类型、必填性、允许更新与 `Fn::GetAtt` 返回，本页与[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)已按官方资源定义整理；服务顶层必填性与返回属性清单可直接采用。完整枚举、版本差异与准入条件以[目标 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)或官方资源 schema 为准。
- **ROS schema 与产品 API**：产品 API 元数据用于核对 API 行为，不能替代 ROS 创建输入与返回定义。场景、后端类型、白名单与连通性查[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)与[服务发布与共享](https://help.aliyun.com/zh/privatelink/share-your-service/)；独立挂载与消费侧字段分别查[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)和[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)，不要混用另一资源的输入。
- **未核实项**：网络不可达只说明当前环境无法访问外网，不代表资源、属性或取值不支持，也不据此改写已核实的类型、必填性或返回属性。工程源码、模板校验数据或元数据缓存不是官方资源定义；仍无法核实的项保留未核实标注，不臆造完整枚举、必填性或返回属性。

## 按资源分清输入边界

- **先分清创建与只读查询**：需要由栈新建或配置终端节点服务时声明创建类资源 `ALIYUN::PrivateLink::VpcEndpointService`；只想读取已有服务的信息时不声明该资源（声明即会真实创建服务），改用对应查询接口，查询结果字段与创建资源的返回属性不是同一清单。
- **服务创建**：`VpcEndpointService.Properties` 的服务顶层属性在官方属性表中全部标注为“必须＝否”，该类型没有顶层必填属性，按业务需要设置即可；必填字段只位于 `Resource[]`（`ZoneId`、`ResourceId`、`ResourceType`）与 `Tags[]`（`Key`）的列表项内。因此“按资源定义补齐全部必填属性”对本类型意味着：声明 `Resource` 或 `Tags` 时把列表项必填字段在取值中给全，而不是给服务顶层补出属性，也不要把顶层可选读成必填。顶层可选不等于空发布可用，服务仍需内联 `Resource` 或后续挂载才有后端。
- **内联后端**：`Properties.Resource[]` 的 `ZoneId`、`ResourceId`、`ResourceType` 是列表项必填 String，创建后不可更新。把 `Resource` 整体作为 Json 外部输入时，调用方仍须在取值中补齐这三项；`ServiceResourceType` 是服务级属性，不能替代列表项 `ResourceType`。
- **独立挂载**：`VpcEndpointServiceAttachment` 使用自己的 `ServiceId`、`ResourceId`、`ResourceType`、`ZoneId` 等字段，层级与条件见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。不要把服务级 `User`、`AutoAcceptEnabled`、`ConnectBandwidth` 照搬进 Attachment，也不要把 Attachment 的顶层 `ZoneId` 写成服务顶层字段。
- **消费侧终端节点**：`VpcEndpoint` 使用 `VpcId`、`ServiceId`/`ServiceName` 二选一、`Zone` 等，见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。提供方白名单和后端挂载不是终端节点输入；服务侧 `Resource[].ZoneId` 与终端节点 `Zone[].ZoneId`/`VSwitchId` 属于不同资源，不能互相照搬。

## 输入类型与必填性的核对顺序

1. 查目标 ROS 资源文档的属性路径与类型，再映射 ROS Parameters：Boolean（`AutoAcceptEnabled`、`ZoneAffinityEnabled`、`DeletionForce`）用 Boolean，`AllowedValues` 写布尔字面量 `true`/`false`，不要改成 String 或字符串 `"true"`；Integer（`ConnectBandwidth`）用 Number，其 100~1024 是连续取值范围而非枚举，调用方未明确枚举时不要写成只含端点的 `AllowedValues`；List（`Resource`、`User`）用 Json；String（`ServiceDescription`）用 String。
2. 业务只允许某个布尔值时，用 Boolean 参数和对应布尔 `AllowedValues` 表达；不要把业务约束改写成字符串枚举。
3. 必填性由“无 `Default`”体现：未传值且无 `Default` 时 ROS 报错。`Required` 仅在前端表单体现效果、不影响参数验证；调用方要求必填输入时省略 `Default` 即可，未要求 `Required` 时不补写，也不要用默认值掩盖调用方必须提供的输入。
4. 参数与输出只保留调用方要求的定义项；`Description` 等可选说明字段不默认补齐，也不改变属性类型、必填性或嵌套 schema。输出至少需要 `Value`；`Condition` 是否写入由业务分支决定，不因服务创建而自动附加。
5. 每个外部输入都要在目标资源 `Properties` 中显式引用到对应属性；列表或对象整体传入时，仍要核对嵌套必填字段。不要只声明参数而未绑定，或把另一资源的同名/近名属性当作本资源输入。
6. `NoEcho` 用于掩码敏感参数值，Json 参数也可设置；是否掩码由调用方对敏感性的要求决定，不由属性的 ROS 类型推导，也不改变属性类型、必填性与嵌套 schema。`Confirm` 的二次确认仅适用于 String 且 `NoEcho=true` 的参数，不要把该限制误套到 `NoEcho`。

## 返回属性与下游引用

- 服务创建后生成 `ServiceId`、`ServiceName`、`ServiceDomain` 等；同栈下游用 `Fn::GetAtt` 读取目标资源文档列出的返回属性，第一个元素指向本模板实际声明的服务资源逻辑 ID。逻辑 ID 由调用方或模板作者定义、在模板内唯一，`Type` 的类型短名只是资源类型取值、不是默认逻辑 ID：调用方在需求中点名的服务资源名称就是应声明并引用的逻辑 ID，参数命名与 `Ref`/`Fn::GetAtt` 都指向该名称；调用方已指定该 ID 时保持一致，不用类型短名替代。需要服务 ID 时取 `ServiceId`，需要服务名称时取 `ServiceName`，需要服务域名时取 `ServiceDomain`；三者是不同返回属性，不能互相替代，也不要用创建前的输入参数臆造返回值。服务与终端节点各自可用的完整返回属性清单分别见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- **服务标识的归属**：`ServiceId`、`ServiceName`、`ServiceDomain` 由服务资源创建后返回。终端节点资源也返回 `ServiceId`、`ServiceName`，但那是它关联的服务标识，终端节点自身标识是 `EndpointId`、`EndpointDomain`、`ZoneDomains`。要导出新建服务的标识，只能读服务资源的返回属性，不能用终端节点返回、输入参数或创建前臆造的取值代替。
- `Ref` 的返回语义按目标资源 schema 核对；不能因为资源名或服务名相近就假设 `Ref` 等价于某个返回属性。下游要求服务 ID 时，使用文档明确的 `ServiceId` 返回属性。
- 输出错误时先分清创建资源的 `Fn::GetAtt` 返回属性与只读查询 API/数据源字段；两者不是同一清单，查询字段另查对应 API 文档，不互相替代。
- 跨栈或跨账号时，把提供方输出的 `ServiceId` 或 `ServiceName` 作为使用方参数传入；不在消费栈重复声明服务。
- 创建成功不代表连接可用：仍需白名单、审批、后端健康、可用区匹配与实际网络权限。

## 容易踩什么坑

- 把 Boolean 写成 String、Integer 写成 String、List 写成 String 或逗号分隔字符串；Json 参数仍要满足嵌套 schema。
- 给必填输入额外写入 `Required`，或给参数/输出补加调用方未要求的 `Description`；`Required` 仅影响前端表单、不是参数验证开关，必填性用无 `Default` 表达，也不要用默认值掩盖必须提供的输入，说明性字段仅在调用方明确要求时设置。
- 只声明参数而未绑定到目标属性，或把附件/终端节点输入误用到服务创建。
- 把 `ServiceId`、`ServiceName`、`ServiceDomain` 混用，或用输入参数代替创建后的返回属性。
- 把终端节点关联的服务标识当成服务资源自身输出，或把创建类资源当作只读查询使用。
- 把类型短名当作默认服务资源逻辑 ID，或调用方已点名资源仍改用类型短名，使 `Fn::GetAtt` 指向未声明资源；服务 ID 只能取实际声明的服务资源 `ServiceId`。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。
- [ALIYUN::PrivateLink::VpcEndpointServiceAttachment ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[ROS 输出（Outputs）](https://help.aliyun.com/zh/ros/user-guide/outputs)、[ROS 资源（Resources）语法](https://help.aliyun.com/zh/ros/user-guide/resources)（资源逻辑 ID 自定义且唯一，供 Ref/Fn::GetAtt/DependsOn 引用）。
- [什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)、[集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)。
