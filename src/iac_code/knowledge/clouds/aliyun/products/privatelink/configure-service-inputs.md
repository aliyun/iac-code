# 核对终端节点服务的输入与返回

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

创建或配置 `ALIYUN::PrivateLink::VpcEndpointService` 且需要字段事实与必填清单时读取本页。既有服务变更、输入或返回排错见[服务输入变更与排错](knowledge://clouds/aliyun/products/privatelink/service-input-change-and-troubleshooting.md)。是否发布与挂载方式见主入口；后端类型、地域、计费、独立挂载与消费侧字段按对应专题核对。

## 发布前置按决策先后直查

1. **后端与挂载方式**：后端已存在、支持 PrivateLink 且与服务同地域；创建时已确定且同生命周期用内联 `Resource`，晚确定、增量或独立管理才用独立挂载，判断见主入口。
2. **白名单与审批**：`User` 账号白名单与 `AutoAcceptEnabled` 连接审批是独立前提，见下文字段事实。
3. **创建前定付费方**：提供方与使用方先约定 `Payer` 再创建服务；该字段创建后不可更新。
4. **带宽等可更新运行参数**：`ConnectBandwidth` 为默认连接带宽峰值，创建前在 `100~1024` Mbps 区间内定值，后续按明确请求原地调整。

本节与“字段事实”用于发布前的输入核对。

## 字段层级与必填性

- 新建或配置服务声明创建类资源 `ALIYUN::PrivateLink::VpcEndpointService`；只读取已有服务不声明该资源，改用对应查询能力。创建资源返回属性与只读查询字段不是同一清单，以各自官方定义为准。
- 已按官方属性表核对：服务顶层属性均为可选、无顶层必填项；必填约束只在 `Resource[]` 的 `ZoneId`、`ResourceId`、`ResourceType` 与 `Tags[]` 的 `Key`。声明这些列表时补齐项内必填字段；未点名的可选顶层属性不默认补加，也不要虚构顶层默认项。顶层可选不等于空发布可用，仍需内联 `Resource` 或后续挂载。
- `Resource[].ZoneId`、`Resource[].ResourceId`、`Resource[].ResourceType` 为列表项必填 String，创建后不可更新，变更按替换处理；一个服务最多 20 个服务资源。`Resource[].ResourceType` 常见示例包括 `slb`（CLB），完整取值与后端组合以目标 schema 为准。
- 服务侧 `Resource[].ZoneId`、独立挂载资源顶层 `ZoneId` 与终端节点 `Zone[].ZoneId`/`VSwitchId` 各属其资源；`User`、`AutoAcceptEnabled`、`ConnectBandwidth` 等服务级字段不照搬进挂载或消费侧输入。
- 未摘录的取值枚举、版本差异、准入条件与查询字段以[目标资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)或官方 schema 为准；未摘录字段不推断为支持或不支持。

## 字段事实

- `User`：账号 ID 白名单列表，最多 20 个账号；属性名不是 `UserId`，单账号也写单元素列表。白名单与连接审批独立。
- `AutoAcceptEnabled`：Boolean；`true` 自动接受连接请求，`false`（默认）需提供方审批。自动接受不能替代白名单核对。
- `Payer`：String、非必填、创建后不可更新；官方仅列 `Endpoint`（服务使用方付费）与 `EndpointService`（服务提供方付费），摘录未给默认值，未显式设置时不推断默认付费方或计费规则。
- `ConnectBandwidth`：Integer、可选、允许更新，是默认连接带宽峰值，不是保底带宽或任意整数；取值 100~1024 Mbps，连续区间不是枚举，官方未给默认值。创建前按双方约定定值；后续按明确请求原地调整，不重建服务，未请求的白名单、审批与挂载保持原值。属性表未描述限速执行或计费结果，不据此推断；`Payer` 不可更新，勿混为同类运行参数。
- `ServiceDescription`：String，2~256 字符且以英文字母或汉字开头，允许更新。

## 参数映射

- 属性外部化为栈参数时按官方类型映射：`Integer` 用 `Number`，`Boolean` 用 `Boolean`，`String` 用 `String`，`List`/对象用 `Json`；不要把另一资源的同名字段、层级或类型照搬。
- `Parameters.Type` 与 `AllowedValues` 元素保持同一 JSON 字面量类型；`Boolean` 参数的允许值写不带引号的 `true`/`false`，写成带引号的 `"true"` 后元素是字符串，应按输入参数错误处理。业务约束限定唯一取值时逐项写入对应参数，不因统一格式加引号。见[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 无默认值的必填参数用省略 `Default` 表达：创建资源栈时未传入参数值，ROS 先检查 `Default`，未定义默认值则报错。不补 `Required: true`；官方参数语法把它标注为仅前端体现效果、不影响参数验证。`Required` 与资源属性表的“必须”列是两层判断。

## 返回属性与下游引用

- 服务 `Fn::GetAtt` 返回 `Arn`、`MaxBandwidth`、`MinBandwidth`、`ServiceDescription`、`ServiceDomain`、`ServiceId`、`ServiceName`，已按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)核对；`ServiceId` 即服务 ID。
- `ServiceId`、`ServiceName` 与 `ServiceDomain` 含义不同，不能互相替代；`ServiceId`/`ServiceName` 在服务创建后生成。导出新建服务标识只能读服务资源返回，不能用输入参数、终端节点返回或创建前取值代替。
- 终端节点也返回 `ServiceId`/`ServiceName`，但那是其关联服务的标识；终端节点自身标识是 `EndpointId`、`EndpointDomain`、`ZoneDomains`，完整清单见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- 服务按条件启用时，读取其返回的输出应与该资源分支保持一致，避免引用不会创建的资源。跨栈或跨账号由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入；不在消费栈重复声明服务。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：`ConnectBandwidth` 为 Integer、可选、允许更新的默认连接带宽峰值，取值范围 100~1024、单位 Mbps；`Payer` 仅列 `Endpoint`/`EndpointService`，非必填且不允许更新，未给默认值；[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)（default maximum bandwidth，100 to 1024，Mbit/s）。
- [ALIYUN::PrivateLink::VpcEndpointServiceAttachment ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：参数类型与 `AllowedValues` 字面量；未传值时由 `Default` 决定使用默认值还是报错，`Required` 仅前端体现、不影响参数验证。
