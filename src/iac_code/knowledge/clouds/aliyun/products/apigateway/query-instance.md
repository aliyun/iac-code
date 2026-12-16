# 查询已有网关实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`DATASOURCE::ApiGateway::Instance` 按必填 `InstanceId` 只读查询单个已存在的网关实例，不创建、不修改、不接管其生命周期；数据源资源与实例资源一样声明在模板 `Resources` 段。查询对象是传统 API 网关（原 API 网关）体系的实例，云原生 API 网关/AI 网关实例不在其查询范围；需要确认既有实例的产品形态与规格，或业务目标是云原生 API 网关、AI 网关时，先按[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)确认形态，再决定是否复用本数据源。迁移复用栈外既有实例时用本数据源保护既有实例，新建并纳管实例是另一决策（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)）。复用后按下文「栈更新时是否刷新」决定是否跟踪栈外变更。本页必填项、`RefreshOptions` 取值与输出属性名已按官方数据源正文核实，完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)。

## 实例 ID 从哪里来

`InstanceId` 的两种来源对应两种依赖结构；`<...>` 是占位符，按实际模板中的逻辑 ID 替换：

- **栈外已有实例**：`{"Ref": "<String参数逻辑ID>"}`。ID 由调用方提供，模板内没有资源依赖，适合复用现有环境；实例必须已存在，否则查询失败。
- **同栈新建的实例**：`{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`。数据源隐式依赖实例资源，ROS 先创建实例、后执行查询。

若只需要实例资源自身的返回值，直接对实例资源使用 `Fn::GetAtt` 即可，不必额外声明数据源；只有需要数据源独有属性时才引入数据源，归属对比见下文「按用途选择输出」。

## 切换查询对象：修改 InstanceId，不用 RefreshOptions

官方数据源正文将 `InstanceId` 标注为 String、必填且允许更新（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）。必填表示每次配置都必须给出要查询的实例 ID，不表示模板首次提交后不可修改；同一模板要把只读复用目标从实例 A 换到实例 B，应修改数据源 `Properties.InstanceId` 指向的值或参数绑定，并确认新 ID 对应的实例已存在。这只是更换查询输入，不改变数据源只读边界。`RefreshOptions` 是可选且允许更新的刷新策略，只决定资源栈更新时是否重新查询，不能承载实例 ID；把 `Never` 改成 `Always` 不能代替修改 `InstanceId`，模板仍会按原 `InstanceId` 查询旧目标。本页不展开资源替换或更换 ID 后的输出刷新联动；刷新取舍见下节。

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
- **类型名段与属性名不是命名依据**：`DATASOURCE::ApiGateway::Instance` 与 `ALIYUN::ApiGateway::Instance` 中的 `Instance` 是资源类型名段，`InstanceId` 是数据源的必填输入属性名（同时也是输出属性名），两者都不是资源逻辑 ID，也不是外部输入参数名。调用方以「某逻辑 ID 对应 ApiGateway 产品的 Instance 类型」描述目标资源时，逻辑 ID 以调用方明确给出的为准，不要据此把资源逻辑 ID 改名为 `Instance`，也不要把输入参数直接命名为 `InstanceId`。逻辑 ID 识别、「逻辑 ID 拼接属性原名」的参数命名约定与下游 `Ref`/`Fn::GetAtt` 同步的完整核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)；这类改名会让模板结构仍然合法、离线 JSON 解析查不出来。出现输入参数或输出引用问题时，先按该页逐个资源核对调用方的明确绑定、其余参数的命名与下游引用，并确认没有误用另一资源所需的输入，不要先归咎于产品字段错误。
- **刷新默认值误解**：未写 `RefreshOptions` 不等于栈更新时自动重新查询；按上文「栈更新时是否刷新」核对取舍，并确认 `InstanceId` 指向已存在实例、没有无依据地添加可选属性。
- 离线校验只核对结构与引用合法性；实例是否存在、权限是否足够需部署前确认。未列出的输出不代表不存在，使用前查官方 schema，不要凭记忆追加字段。
- **交付核验**：写入后用 Python `json` 解析确认模板结构，再按本页输出归属、刷新取舍与条件声明逐项核对；只改目标资源及调用方明确指定的绑定，保留模板其余字段和值，不自行给输出添加 `Label` 等元数据。工具失败处置与未覆盖、被截断字段的核对按需见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
