# 查询已有网关实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`DATASOURCE::ApiGateway::Instance` 按必填 `InstanceId` 只读查询单个已存在的网关实例，不创建、不修改、不接管其生命周期；数据源资源与实例资源一样声明在模板 `Resources` 段。迁移复用栈外既有实例时用本数据源保护既有实例，新建并纳管实例是另一决策（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)）。复用后按下文「栈更新时是否刷新」决定是否跟踪栈外变更。本页必填项、`RefreshOptions` 取值与输出属性名已按官方数据源正文核实，完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)。

## 实例 ID 从哪里来

`InstanceId` 的两种来源对应两种依赖结构；`<...>` 是占位符，按实际模板中的逻辑 ID 替换：

- **栈外已有实例**：`{"Ref": "<String参数逻辑ID>"}`。ID 由调用方提供，模板内没有资源依赖，适合复用现有环境；实例必须已存在，否则查询失败。
- **同栈新建的实例**：`{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`。数据源隐式依赖实例资源，ROS 先创建实例、后执行查询。

若只需要实例资源自身的返回值，直接对实例资源使用 `Fn::GetAtt` 即可，不必额外声明数据源；只有需要数据源独有属性时才引入数据源，归属对比见下文「按用途选择输出」。

## 栈更新时是否刷新

`RefreshOptions` 是可选且允许更新的属性，决定资源栈更新时是否重新查询数据源，官方有效值为（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）：

- **`Never`（默认值）**：更新堆栈时从不刷新；未显式写入即取该默认值。
- **`Always`**：更新堆栈时始终刷新，每次资源栈更新都重新查询实例，输出来自刷新时刻的实例配置。

取舍只看下游是否需要栈外修改后的最新输出：默认 `Never` 下，实例在栈外被修改后再更新栈，出口地址、ACL、规格等输出可能仍停留在上次查询结果，据此生成的下游配置会沿用旧值。模板把数据源输出生成下游访问白名单、ACL 关联或迁移配置，且需要每次栈更新读取最新实例配置时，显式写 `"RefreshOptions": "Always"`；否则保留默认 `Never`（可不显式写入），不要仅为稳妥主动添加该属性。它只控制刷新，无论取值如何都不创建、不修改实例。

## 按用途选择输出

数据源输出比实例资源返回值丰富，常见分组如下；完整列表见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)：

- **访问控制**：`AclId`、`AclName`、`AclStatus`、`AclType`。
- **网络出口**：`InternetEgressAddress`、`VpcEgressAddress`、`ClassicEgressAddress`、`VipTypeList`，以及 IPv6 与内网相关的 `EgressIpv6Enable`、`SupportIpv6`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。
- **规格与容量排查**：`InstanceSpec`、`InstanceSpecAttributes`、`InstanceRpsLimit`、`InstanceType`。
- **计费与到期**：`PaymentType`、`CreateTime`、`ExpiredTime`。
- **网络归属**：`UserVpcId`、`UserVswitchId`、`VpcOwnerId`。
- **位置与标识**：`InstanceId`、`InstanceName`、`ZoneId`、`ZoneLocalName`、`HttpsPolicy`。

**输出归属对比**（`Fn::GetAtt` 取错资源类型会失败）：上述分组均为数据源输出，其中 `InstanceId`、`InstanceType`、`InternetEgressAddress`、`VpcEgressAddress`、`EgressIpv6Enable`、`SupportIpv6`、`VpcIntranetEnable`、`VpcSlbIntranetEnable` 与实例资源共有，其余（如 `AclId`、`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType`、`InstanceRpsLimit`、`UserVpcId`、`ClassicEgressAddress`）仅数据源可输出；`Arn` 仅实例资源可输出，即实例资源返回值为 `Arn` 加上述共有属性，只读查询场景无需再读新建专题；创建并纳管实例的决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。

`Fn::GetAtt` 的第一个元素必须是数据源自身的逻辑 ID，最短输出写法为 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AclId"]}`；取到的是查询结果，不代表数据源创建或变更了实例。

## 按环境开关查询

数据源资源与引用它的输出都可以挂 `Condition`，条件为假时不查询、输出不生效。`Condition` 取值必须是 `Conditions` 中已声明的条件名；条件名、开关参数与枚举值由模板设计决定，不是产品固定约束。模板已有条件时直接沿用已声明的条件名，无需新写条件函数或另读通用模板页；仅在需要新写条件函数时见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 核对与易错边界

- **输出属性集混淆**是最常见失败：取属性前先按上文「按用途选择输出」的归属对比确认字段属于哪个资源类型，不要对实例资源取数据源独有字段，反之亦然。
- **刷新默认值误解**：未写 `RefreshOptions` 不等于栈更新时自动重新查询；按上文「栈更新时是否刷新」核对取舍，并确认 `InstanceId` 指向已存在实例、没有无依据地添加可选属性。
- 离线校验只核对结构与引用合法性；实例是否存在、权限是否足够需部署前确认。未列出的输出不代表不存在，使用前查官方 schema，不要凭记忆追加字段。
- **交付核验**：写入后用 Python `json` 解析确认模板结构，再按本页输出归属、刷新取舍与条件声明逐项核对；只改目标资源及调用方明确指定的绑定，保留模板其余字段和值，不自行给输出添加 `Label` 等元数据。工具失败处置与未覆盖、被截断字段的核对按需见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
