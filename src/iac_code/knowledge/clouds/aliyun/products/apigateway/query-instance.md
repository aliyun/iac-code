# 查询已有网关实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`DATASOURCE::ApiGateway::Instance` 按必填 `InstanceId` 查询一个已存在的网关实例并返回只读属性，不创建、不修改实例；需要创建实例时用 `ALIYUN::ApiGateway::Instance`，见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。属性与输出完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)。

## 实例 ID 从哪里来

`InstanceId`（string，必填）的两种来源对应两种依赖结构（`<...>` 为占位符，按用户指定的逻辑 ID 替换）：

- **栈外已有实例**：`{"Ref": "<String参数逻辑ID>"}`，ID 由调用方提供，模板内无资源依赖，适合复用现有环境；实例必须已存在，否则查询失败。
- **同栈新建的实例**：`{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，形成数据源对实例资源的隐式依赖，ROS 先创建实例、后执行查询。

不要把环境/交付开关或其他资源输入当作实例 ID；是否启用查询由 `Condition` 表达，不改变 `InstanceId` 的语义。

若只需实例资源自身的返回值（如 `InstanceId`、出口地址），可直接对实例资源 `Fn::GetAtt`，不必额外声明数据源；只有需要数据源独有属性（如 `AclId`、`InstanceName`、`PaymentType`）时才引入数据源。

## 栈更新时是否刷新

`RefreshOptions`（string，可选）是栈更新时数据源的刷新策略，`AllowedValues` 为 `Always`、`Never`：默认 `Never`，栈更新时从不重新查询数据源；`Always` 表示栈更新时始终刷新（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）。对查询时效敏感的访问控制判断见[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)。

## 要取什么信息，就从数据源输出取

数据源输出比实例资源返回值丰富，按用途分组（完整列表见官方文档）：

- **访问控制**：`AclId`、`AclName`、`AclStatus`、`AclType`。实例资源不返回这些字段，要输出 ACL ID 必须经数据源；字段语义、核对顺序与只读边界见[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)。
- **网络出口**：`InternetEgressAddress`、`VpcEgressAddress`、`ClassicEgressAddress`、`VipTypeList`，以及 IPv6 与内网相关的 `EgressIpv6Enable`、`SupportIpv6`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。
- **规格与容量排查**：`InstanceSpec`、`InstanceSpecAttributes`、`InstanceRpsLimit`、`InstanceType`。
- **计费与到期**：`PaymentType`、`CreateTime`、`ExpiredTime`。
- **网络归属**：`UserVpcId`、`UserVswitchId`、`VpcOwnerId`。
- **位置与标识**：`InstanceId`、`InstanceName`、`ZoneId`、`ZoneLocalName`、`HttpsPolicy`。

`Fn::GetAtt` 第一个元素必须是数据源自身的逻辑 ID，最短输出写法 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AclId"]}`；取到的是查询结果，不代表数据源创建或变更了实例。

## 按环境开关查询

数据源资源与引用它的输出都可以挂 `Condition`，条件为假时不查询、输出不生效；`Condition` 取值必须是 `Conditions` 中已声明的条件名，逐字引用。条件名、开关参数与枚举值由用户指定，不是产品固定约束。条件函数写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。输出取 `AclId` 这类数据源独有字段时，`Fn::GetAtt` 必须指向数据源逻辑 ID，不能指向实例资源。

## 常见故障与配置排查

- **类型名与输入绑定错误**：查询单个实例用单数类型 `DATASOURCE::ApiGateway::Instance`，逐字使用，不要凭记忆改写为复数/列表类型，输出也不是按实例下标取值的实例列表；`InstanceId` 必须绑定调用方提供的实例 ID 参数，或同栈实例资源的 `InstanceId` 返回值；不要误用 `ALIYUN::ApiGateway::Instance` 的创建属性、环境/交付开关或数据源自身作为查询目标。
- **资源必填与参数定义混淆**：[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)把 `InstanceId`（string）的必填性列在资源 `Properties` 下，只约束资源本身；承载实例 ID 的调用方参数按 `String` 声明，参数类型随所承载值的类型确定，不从其他参数复制。参数写法、默认值与元数据见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，按调用方明确要求取舍：不能从资源属性表推断额外参数键，也不要把资源的“必填”转写成参数定义里表示必填的额外键；参数可用键以参数规范为准。
- **输出属性集混淆**：`Arn` 仅实例资源可输出；`AclId`、`AclName`、`AclStatus`、`AclType`、`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType`、`InstanceRpsLimit`、`UserVpcId`、`ClassicEgressAddress` 等仅数据源可输出；两者共有 `InstanceId`、`InstanceType`、`InternetEgressAddress`、`VpcEgressAddress`、`EgressIpv6Enable`、`SupportIpv6`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。取属性前先确认字段属于哪个资源类型的合法输出列表。
- **输出时效误判**：用旧输出判断当前 ACL、规格或计费状态前，先按上文确认 `RefreshOptions` 与查询时点。
- **只读边界误判**：查询输出不代表已修改实例或 ACL，也不代表已验证请求放通；复用实例做访问控制决策时见[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)。查询后想调整实例配置（安全策略、名称、规格、可用区、计费）时，先按[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)核对更新边界，数据源不承担变更。
- `InstanceId` 必填且指向已存在实例，`RefreshOptions` 取值在 `Always`、`Never` 内；数据源只做查询，创建必须用 `ALIYUN::ApiGateway::Instance`。
- 模板结构校验只核对结构与引用合法性，实例是否存在、权限是否足够、运行时是否放通须部署前经官方渠道确认。
- 未列出的输出不代表不存在，使用前查官方 schema，不要凭记忆追加字段。
