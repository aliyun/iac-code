# 核对终端节点服务的输入与返回

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页核对 `ALIYUN::PrivateLink::VpcEndpointService` 的创建输入、字段层级、付费方决策与返回属性，用于发布自建服务前判断字段归属、创建前约定和下游引用。是否发布与挂载方式见主入口；后端类型准入、地域、计费与发布运维见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，独立挂载字段见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)，消费侧字段见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。排查输入、类型、必填性与返回错误时先定位目标资源与属性路径，勿套用另一资源字段。

## 字段层级与必填性

- **创建与只读查询**：新建或配置服务声明创建类资源 `ALIYUN::PrivateLink::VpcEndpointService`；只读取已有服务不声明该资源，改用对应查询能力。创建资源返回属性与只读查询字段不是同一清单，以各自官方定义为准。
- **顶层与列表项分层**：官方属性表中服务顶层属性均为可选；必填约束出现在 `Resource[]` 的 `ZoneId`、`ResourceId`、`ResourceType` 与 `Tags[]` 的 `Key`。声明这些列表时补齐项内必填字段；未点名的可选顶层属性不默认补加。顶层可选也不等于空发布可用，仍需内联 `Resource` 或后续挂载。
- **内联后端**：`Resource[].ZoneId`、`Resource[].ResourceId`、`Resource[].ResourceType` 为列表项必填 String，创建后不可更新，变更按替换处理；一个服务最多 20 个服务资源。`Resource[].ResourceType` 常见示例包括 `slb`（CLB），完整取值与后端组合以目标 schema 为准。
- **跨资源字段不互抄**：服务侧 `Resource[].ZoneId`、独立挂载资源顶层 `ZoneId` 与终端节点 `Zone[].ZoneId`/`VSwitchId` 各属其资源；`User`、`AutoAcceptEnabled`、`ConnectBandwidth` 等服务级字段不照搬进挂载或消费侧输入。
- **证据边界**：完整枚举、版本差异、准入条件与查询字段以[目标资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)或官方 schema 为准；未摘录字段不推断为支持或不支持。

## 创建前决策：付费方与变更边界

- 提供方发布服务前先与使用方确认连接费用由谁承担，再写入 `Payer`。官方 ROS 属性表只列 `Endpoint`（服务使用方付费）与 `EndpointService`（服务提供方付费）两个取值，并把该字段标注为 String、非必填、不允许更新；摘录未给默认值，未显式设置时不据此推断默认付费方或计费规则。
- 创建后不能把付费方当作可随时调整的运行参数。后续费用约定变化或模板迁移需要改 `Payer` 时，先按不可更新属性的替换或另建服务边界规划，并与使用方确认新服务标识、白名单、挂载和消费侧切换；不能只修改模板值后当作原地更新，具体变更语义以官方资源定义为准。
- 不要把 `Payer` 与 `ConnectBandwidth`、`ServiceDescription` 等允许更新的字段混为一类：后两者可按明确请求原地调整，付费方变更须走不可更新边界。发布前提与运维分流见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，仅调整删除策略的迁移判断见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。

## 会改变配置结论的属性

- `User`：账号 ID 白名单列表，最多 20 个账号；属性名不是 `UserId`，单账号也写单元素列表。白名单与连接审批是独立前提。
- `AutoAcceptEnabled`：Boolean；`true` 自动接受连接请求，`false`（默认）需提供方审批。选择自动接受不能替代白名单核对。
- `ServiceResourceType`：服务级可选属性，常见示例 `slb`/`alb`/`nlb`/`gwlb`，创建后不可更新；与 `Resource[].ResourceType` 层级不同，不能替代或平铺。只指定后端实例类型时用列表项字段；服务级类型仅在业务明确要求时设置。
- `ConnectBandwidth`：Integer，默认连接带宽，取值范围 100~1024 Mbit/s；范围约束不是枚举。
- `ServiceDescription`：String，2~256 字符且以英文字母或汉字开头，允许更新。
- `DeletionForce`：Boolean，允许更新；`true` 强制删除，`false` 不强制删除。英文资源摘要说明即使存在终端节点连接也删除终端节点服务并标注 `False` 为默认值，中文属性表未标注默认值；删除连带范围不在本页推断，删除服务前先核对连接影响与官方删除语义。仅调整该开关的迁移与既有资源保护见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- `ZoneAffinityEnabled`：Boolean，默认 `false`；开启后服务域名按可用区就近解析。排查解析不就近见[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)。
- **参数类型与允许值字面量**：`Parameters.Type` 与 `AllowedValues` 元素保持同一 JSON 字面量类型；`Boolean` 参数的允许值写不带引号的 `true`/`false`，写成带引号的 `"true"` 后元素是字符串，与 `Type: Boolean` 不匹配，应按输入参数错误处理，不能当作仍有效的布尔约束。业务约束限定唯一取值时逐项写入对应参数，不因统一格式而加引号。Boolean、Integer、List/String 的参数类型映射以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)和[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)为准。
- **必填参数表达**：ROS 判定必填的机制是：创建资源栈时未传入参数值，先检查 `Default`，未定义默认值则报错。无默认值的必填参数用省略 `Default` 表达即可，不要再补 `Required: true`——官方参数语法把它标注为仅前端体现效果、不影响参数验证，写入后参数并不会更必填；复核必填性时只以 `Default` 为判据。`Required` 与资源属性表的“必须”列也是两层判断。见[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## 返回属性与下游引用

- 服务 `Fn::GetAtt` 返回 `Arn`、`MaxBandwidth`、`MinBandwidth`、`ServiceDescription`、`ServiceDomain`、`ServiceId`、`ServiceName`，完整清单以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)为准。
- `ServiceId`、`ServiceName` 与 `ServiceDomain` 含义不同，不能互相替代；`ServiceId`/`ServiceName` 在服务创建后生成。导出新建服务标识只能读服务资源返回，不能用输入参数、终端节点返回或创建前取值代替。
- 终端节点也返回 `ServiceId`/`ServiceName`，但那是其关联服务的标识；终端节点自身标识是 `EndpointId`、`EndpointDomain`、`ZoneDomains`，完整清单见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- 服务按条件启用时，读取其返回的输出应与该资源分支保持一致，避免引用不会创建的资源。
- 跨栈或跨账号由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入；不在消费栈重复声明服务。

## 容易踩什么坑

- 只读取已有服务却声明 `ALIYUN::PrivateLink::VpcEndpointService`，造成重复创建。
- 把终端节点返回的关联服务标识当作新建服务自身的 `ServiceId`/`ServiceName` 输出。
- 声明 `Resource` 或 `Tags` 时漏填列表项必填字段，却误以为顶层可选属性也需要逐项补齐。
- 把服务级 `ServiceResourceType` 与 `Resource[].ResourceType` 混用，或把服务、挂载、终端节点的同名字段互相照搬。
- 把 `ConnectBandwidth` 的连续范围当作枚举，或把 `User` 写成单个账号字符串。
- 开启 `AutoAcceptEnabled` 后仍不核对 `User` 白名单，把连接审批与访问授权混为一个条件。
- 把 `DeletionForce` 的 `true` 当保护开关，或把默认值与完整删除语义写成跨版本结论。
- 把 `Type: Boolean` 参数的 `AllowedValues` 写成 `["true"]`；引号会把允许值变成字符串，破坏与参数类型的一致性。
- 为表达必填给参数补写 `Required: true`：该键不参与参数验证，写入后参数不会更必填；必填判据仍是省略 `Default`，未传值且无默认值时创建资源栈才报错。
- 把 `Payer` 当作可随时调整的运行参数，或因 `ConnectBandwidth`、`ServiceDescription` 可更新而照搬原地修改思路；付费方须创建前定值，变更按不可更新边界规划。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：`Payer` 仅列 `Endpoint`/`EndpointService`，非必填且不允许更新，未给默认值；[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。
- [ALIYUN::PrivateLink::VpcEndpointServiceAttachment ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：参数类型与 `AllowedValues` 字面量；未传值时由 `Default` 决定使用默认值还是报错（必填判据），`Required` 仅前端体现、不影响参数验证。
