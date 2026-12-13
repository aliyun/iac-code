# 查询已有网关实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`DATASOURCE::ApiGateway::Instance` 按必填 `InstanceId` 查询一个已存在的网关实例并返回只读属性，不创建、不修改实例；需要创建实例时用 `ALIYUN::ApiGateway::Instance`，见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。属性与输出完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)。

## 实例 ID 从哪里来

`InstanceId` 的两种来源对应两种依赖结构；`<...>` 是占位符，按实际模板中的逻辑 ID 替换：

- **栈外已有实例**：`{"Ref": "<String参数逻辑ID>"}`。ID 由调用方提供，模板内没有资源依赖，适合复用现有环境；实例必须已存在，否则查询失败。
- **同栈新建的实例**：`{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`。数据源隐式依赖实例资源，ROS 先创建实例、后执行查询。

若只需要实例资源自身的返回值（如 `InstanceId`、`InternetEgressAddress`、`VpcEgressAddress`），直接对实例资源使用 `Fn::GetAtt` 即可，不必额外声明数据源；只有需要数据源独有属性（如 `AclId`、`InstanceName`、`PaymentType`、`ClassicEgressAddress`）时才引入数据源。

## 栈更新时是否刷新

`RefreshOptions` 是可选且允许更新的属性，决定资源栈更新时是否重新查询数据源，官方有效值为（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）：

- **`Never`（默认值）**：更新堆栈时，从不刷新数据源资源。未显式写入即取该默认值；实例配置在栈外被修改后再更新栈，出口地址、ACL、规格等输出可能仍停留在上次查询结果；若据此生成下游白名单，可能沿用旧值做错配置决策。
- **`Always`**：更新堆栈时，始终刷新数据源资源，每次资源栈更新都重新查询实例，输出来自刷新时刻的实例配置。

迁移复用已有实例时，先判断下游是否需要“栈外修改后的最新实例输出”，再决定是否写入该可选属性：

- **需要跟踪**：模板把 `InternetEgressAddress`、`VpcEgressAddress`、`AclId`、`InstanceSpec` 或 `PaymentType` 等数据源输出生成下游访问白名单、ACL 关联或迁移配置，且需要每次栈更新读取最新实例配置时，必须显式写 `"RefreshOptions": "Always"`，并在交付说明中标注取值依据（`Always` 表示栈更新时始终刷新数据源资源）。
- **不需要跟踪**：保留默认 `Never`（可不显式写入），并在交付说明中说明输出可能停留在上次查询结果；不要仅为稳妥主动添加 `RefreshOptions`。
- `RefreshOptions` 只控制刷新，不改变数据源性质：无论取值如何都仅查询实例，不创建、不修改实例；创建实例仍用 `ALIYUN::ApiGateway::Instance`（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)）。

## 按用途选择输出

数据源输出比实例资源返回值丰富，常见分组如下；完整列表见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)：

- **访问控制**：`AclId`、`AclName`、`AclStatus`、`AclType`。实例资源不返回这些字段，要输出 ACL ID 必须经数据源。
- **网络出口**：`InternetEgressAddress`、`VpcEgressAddress`、`ClassicEgressAddress`、`VipTypeList`，以及 IPv6 与内网相关的 `EgressIpv6Enable`、`SupportIpv6`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。
- **规格与容量排查**：`InstanceSpec`、`InstanceSpecAttributes`、`InstanceRpsLimit`、`InstanceType`。
- **计费与到期**：`PaymentType`、`CreateTime`、`ExpiredTime`。
- **网络归属**：`UserVpcId`、`UserVswitchId`、`VpcOwnerId`。
- **位置与标识**：`InstanceId`、`InstanceName`、`ZoneId`、`ZoneLocalName`、`HttpsPolicy`。

`Fn::GetAtt` 的第一个元素必须是数据源自身的逻辑 ID，最短输出写法为 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AclId"]}`；取到的是查询结果，不代表数据源创建或变更了实例。

## 按环境开关查询

数据源资源与引用它的输出都可以挂 `Condition`，条件为假时不查询、输出不生效。`Condition` 取值必须是 `Conditions` 中已声明的条件名；条件名、开关参数与枚举值由模板设计决定，不是产品固定约束。条件函数写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。输出取 `AclId` 等数据源独有字段时，`Fn::GetAtt` 必须指向数据源逻辑 ID，不能指向实例资源。

## 核对与易错边界

- **输出属性集混淆**是最常见失败：`Arn` 仅实例资源可输出；`AclId`、`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType`、`InstanceRpsLimit`、`UserVpcId` 等仅数据源可输出；`InstanceId`、`InstanceType`、`InternetEgressAddress`、`VpcEgressAddress` 等两者共有，`ClassicEgressAddress` 仅数据源返回。取属性前先确认字段属于哪个资源类型的合法输出列表。
- **刷新默认值误解**：未写 `RefreshOptions` 不等于每次栈更新自动重新查询，默认是 `Never`。只有下游配置需要跟踪栈外变更时才显式写 `Always`；交付前同时核对没有无依据地添加可选属性。
- `InstanceId` 必填且指向已存在实例；`RefreshOptions` 取值在 `Always`、`Never` 内，默认 `Never` 在栈更新时不重新查询，依赖最新输出生成下游配置前先核对刷新决策；数据源只做查询，创建实例必须用 `ALIYUN::ApiGateway::Instance`。
- 离线校验只核对结构与引用合法性；实例是否存在、权限是否足够需部署前确认。未列出的输出不代表不存在，使用前查官方 schema，不要凭记忆追加字段。
- 逐项字段核对、失败处置与 Python JSON 解析见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。

## 官方来源

- `DATASOURCE::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance
