# 创建与复用 MaxCompute 项目

本专题对应 ROS 资源 `ALIYUN::MaxCompute::Project`，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)。

## 何时新建，何时复用

- 新建：需要独立的数据、计算配额与权限边界（例如区分业务线或环境）时，在模板中声明 Project；唯一必填属性是 `Name`，计费与默认配额在创建时一并确定。
- 复用：项目已存在时不要重复创建，需要项目名的下游资源（如 [Role](knowledge://clouds/aliyun/products/maxcompute/role-authorization.md)）直接挂接已有项目名字符串或已声明的 String 参数。
- 项目名是各资源关联的唯一纽带，命名要在规划期定好，避免后续靠改名迁移。

## 命名约束（创建前必须核对）

`Name` 必填，官方 `AllowedPattern` 为 `^[a-z][a-z0-9_]{2,27}$`：以小写字母开头，仅含小写字母、数字、下划线，总长 3–28 个字符。大写开头、含连字符、长度不足或超限都会校验失败，这是最常见的创建报错来源。项目名由调用方参数提供时，模板无法预先校验取值，应把上述命名约束写入参数描述，供调用方遵守。

## 计费与计算配额怎么选

- `ChargeType`（可选）指定配额（Quota）付费类型：用量波动、验证期负载选按量付费 `PayAsYouGo`；长期稳定负载评估包年包月 `Subscription`。schema 的 `AllowedValues` 还接受多种等价别名（常见示例：`PostPaid`、`PrePaid`），完整取值以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)为准，不把常见示例当作校验白名单；取值超出 `AllowedValues` 会校验失败。
- `DefaultQuota`（可选）指定项目默认计算资源组（Quota）；需要把项目绑定到特定计算配额时显式填写，配额取值来源查[产品文档](https://help.aliyun.com/zh/maxcompute/)，不凭空编造配额名。
- 以上均为可选项，仅在业务需要改变默认行为时设置，不主动补齐可选属性。

## 访问控制与项目属性配置

- `IpWhiteList`（map）配置项目 IP 白名单，需要限制访问来源时设置；`Properties`（map）承载项目基础属性配置。两者的内部子字段未在离线官方摘要中展开，填写前查官方 schema，不得按字段名或 API/SDK 参数推断 ROS 嵌套结构；map 属性按对象填写，不要当作字符串填 JSON 文本。
- 路径易错点：名为 `Properties` 的属性完整路径是 `Resources.<逻辑ID>.Properties.Properties`，与资源级 `Properties` 对象是两层，核对模板时不要混淆。
- 白名单与项目属性由调用方以 Json 参数传入且内容敏感时，可在参数声明上设置 `NoEcho: true` 避免敏感配置回显；这是参数层面的实践，不改变资源属性本身。

## schema 层级开关

`SupportSchemaLevels`（boolean，可选）控制项目是否支持 schema 层级，官方默认 `False`。业务需要按 schema 层级组织对象时显式设为 `true`；不需要时保持默认。

## 输出与引用边界

- 文档明确的输出属性只有 `Name`，`Fn::GetAtt` 只能取它；下游 Role 或输出项需要项目名时使用该表达式，同栈创建 Role 时的依赖写法见[角色专题](knowledge://clouds/aliyun/products/maxcompute/role-authorization.md)。
- 离线官方摘要未确认对 Project 资源使用 `Ref` 的返回值语义，不要假设 `Ref` 即返回项目名；确有需要先经官方 schema 核实。
