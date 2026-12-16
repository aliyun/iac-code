# 核对终端节点服务的输入与返回

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页核对 `ALIYUN::PrivateLink::VpcEndpointService` 的创建输入、类型映射与返回属性。**本资源创建所需的字段结论与通用写法结论（逻辑 ID 绑定与参数命名、必填性分层、类型映射与 `AllowedValues`、参数元数据、条件与输出引用）都已在本页对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)核实，常规创建与参数映射离线即可作答；查阅范围、跨产品检索与临时故障处理按主入口「查证纪律」执行。**是否发布与挂载方式见主入口；以下专题仅在问题涉及时再读：后端类型准入、地域、计费与发布运维见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，独立挂载字段见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)，消费侧字段见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。排查输入、类型、必填性与返回错误时先定位目标资源与属性路径，勿套用另一资源字段。

## 输入边界：先认资源与名称

- **名称绑定**：资源逻辑 ID 是调用方绑定的名称，`VpcEndpointService` 只是 `Type` 取值，不是默认逻辑 ID。“〈名称〉对应/为〈产品〉的〈类型〉”即名称绑定：左侧名称是逻辑 ID，右侧类型只填 `Type`；名称形似导出/输出/发布动作词（如 `Publish`）也仍是资源名，不是输出名，勿读成“只指定类型、未指定逻辑 ID”而退回类型短名。资源键、`Ref`/`Fn::GetAtt` 第一元素与参数前缀（按逻辑 ID 拼接时）都跟随绑定名。例如绑定名 `Publish`：资源键 `Publish`、属性 `User` 的参数 `PublishUser`、导出服务 ID `Fn::GetAtt: ["Publish", "ServiceId"]`；任何一处改用类型短名都会指向未声明资源。
- **参数命名跟随调用方约定**：ROS 参数名自定义，属性绑定靠 `Properties` 的 `Ref`，参数名不必等于属性名。只有被明确称为参数的名称（如“字符串参数 X”）才原样用作参数名；“另传/补传/设置某属性”点名的是属性，不是参数名。未点名参数按调用方声明的命名约定生成，约定为“按逻辑 ID 拼接属性原名”时参数名＝资源逻辑 ID＋属性原名，不得简化为裸属性名或只取逻辑 ID。`Properties` 的键仍是属性原名，`Ref` 与下游引用同步指向最终参数名。
- **创建与只读查询**：新建/配置服务声明创建类资源 `ALIYUN::PrivateLink::VpcEndpointService`，会真实创建服务；只读已有服务不声明该资源，改查对应查询接口。查询结果字段与创建资源返回属性不是同一清单。
- **必填性分层**：官方属性表中服务顶层属性全部“必须＝否”，创建服务没有必须补齐的顶层属性；必填只在 `Resource[]`（`ZoneId`/`ResourceId`/`ResourceType`）与 `Tags[]`（`Key`）列表项，声明这些列表时给全项内必填字段。“补齐全部必填属性”指补齐这些列表项字段，不是把 `ServiceResourceType`、`Payer`、`ZoneAffinityEnabled` 等可选顶层属性逐项加上；调用方未点名的可选属性不默认补加。顶层可选也不等于空发布可用，仍需内联 `Resource` 或后续挂载。
- **内联后端**：`Resource[].ZoneId`/`ResourceId`/`ResourceType` 为列表项必填 String，创建后不可更新，变更按替换；`Resource` 整体作 Json 输入仍须补齐三项。一个服务最多 20 个服务资源；`Resource[].ResourceType` 已核实常见示例 `slb`（CLB），常规 `slb` 创建无需另行查证，其他类型以官方定义为准。
- **服务级属性**：`User` 是账号 ID 白名单列表，最多 20 个账号，不是 `UserId`，单账号也写单元素列表；`AutoAcceptEnabled` Boolean，`true` 自动接受，`false`（默认）需提供方审批。`ServiceResourceType` 顶层可选，常见示例 `slb`/`alb`/`nlb`/`gwlb`，创建后不可更新，与 `Resource[].ResourceType` 层级不同，不能替代或平铺；只指定后端实例类型写列表项字段，服务级类型仅在业务明确要求时设置。`ServiceDescription` String，2~256 字符、以英文字母或汉字开头，允许更新；完整枚举与字符约束以目标 schema 为准。
- **不混用其他资源输入**：Attachment 与消费侧 `VpcEndpoint` 各有自己的输入清单（见对应专题）。同名/近名字段不跨资源、跨层级互照：服务侧 `Resource[].ZoneId`、独立挂载顶层 `ZoneId` 与终端节点 `Zone[].ZoneId`/`VSwitchId` 各属其资源；服务级 `User`/`AutoAcceptEnabled`/`ConnectBandwidth` 不照搬进挂载或消费侧输入。
- **核对边界**：完整枚举、版本差异与准入以[目标资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)或官方 schema 为准；网络不可达不代表资源/属性/取值不支持，不据此改写已核实事实；工程源码、模板校验数据或元数据缓存不是官方定义，无法核实项保留未核实标注，不臆造枚举、必填性或返回。

## 类型映射与参数写法

1. 按目标属性路径与类型映射 Parameters：Boolean（`AutoAcceptEnabled`/`ZoneAffinityEnabled`/`DeletionForce`）用 Boolean，`AllowedValues` 写布尔字面量 `true`/`false`，勿写 String 或 `"true"`；Integer `ConnectBandwidth` 用 Number，100~1024 Mbit/s 是连续范围非枚举，调用方未明确枚举时勿写只含端点的 `AllowedValues`；List `Resource`/`User` 用 Json；String `ServiceDescription` 用 String。业务只允许某个布尔值时，用 Boolean 参数和对应布尔 `AllowedValues`，勿改字符串枚举。
2. 必填输入省略 `Default`；未传值且无 `Default` 时 ROS 报错。`Required` 仅前端表单效果、不影响验证，未要求时不补写；勿用默认值掩盖必须提供的输入。
3. 参数与输出只保留调用方要求的定义项；`Description` 等可选说明不默认补齐。输出至少需要 `Value`；调用方明确条件名、函数与操作数顺序时逐项照写，资源与输出分别核对是否挂该条件，不自动附加或遗漏。
4. 每个外部输入在目标 `Properties` 显式引用对应属性；列表/对象整体传入仍核对嵌套必填字段，勿只声明未绑定。
5. `NoEcho` 掩码敏感参数值，Json 也可设置；是否掩码由调用方敏感性要求决定，不由 ROS 类型推导，也不改变类型、必填性或嵌套 schema。`Confirm` 仅适用于 String 且 `NoEcho=true`，勿误套到 `NoEcho`。

## 返回属性与下游引用

- 服务 `Fn::GetAtt` 返回 `Arn`/`MaxBandwidth`/`MinBandwidth`/`ServiceDescription`/`ServiceDomain`/`ServiceId`/`ServiceName`，以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)为准。`ServiceId`/`ServiceName`/`ServiceDomain` 不同，不能替代；`ServiceId`/`ServiceName` 创建后生成。
- `Fn::GetAtt` 第一元素指向本模板实际服务逻辑 ID，即调用方绑定的左侧名称。终端节点也返回 `ServiceId`/`ServiceName`，但那是关联服务标识；终端节点自身标识是 `EndpointId`/`EndpointDomain`/`ZoneDomains`，完整清单见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。导出新建服务标识只能读服务返回，不能用终端节点返回、输入参数或创建前取值代替。
- 服务按条件启用时，读其返回的输出挂同一条件，避免引用该分支下不会创建的资源；条件与函数写法见主入口指向的 ROS 专题。
- `Ref` 返回语义按目标 schema 核对，勿因名称相近假设等价某返回属性；下游要服务 ID 用文档明确的 `ServiceId`。输出错误先分清创建 `Fn::GetAtt` 与只读查询 API/数据源字段，两者清单不同，查询字段另查 API。
- 跨栈/跨账号把提供方输出的 `ServiceId`/`ServiceName` 作为使用方参数传入；不在消费栈重复声明服务。

## 容易踩什么坑（写完终查）

绑定名是否贯穿资源键、参数前缀与 `Fn::GetAtt` 第一元素（而非类型短名或输出名）；参数名是否分清“点名参数”与“点名属性＋约定前缀”；输出是否读服务自身创建后返回，而非输入参数、终端节点关联标识或创建前取值；`Resource[]`/`Tags[]` 项内必填字段是否补齐、未点名可选顶层属性是否被默认补加。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。
- [ALIYUN::PrivateLink::VpcEndpointServiceAttachment ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[ROS 输出（Outputs）](https://help.aliyun.com/zh/ros/user-guide/outputs)、[ROS 资源（Resources）语法](https://help.aliyun.com/zh/ros/user-guide/resources)（资源逻辑 ID 自定义且唯一，供 Ref/Fn::GetAtt/DependsOn 引用）。
