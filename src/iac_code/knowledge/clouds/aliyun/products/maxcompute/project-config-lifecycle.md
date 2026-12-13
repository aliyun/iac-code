# 项目配置的创建前定稿与更新边界

何时采用：规划新建 MaxCompute 项目，或想通过更新 ROS 栈调整已有项目的计费、配额、数据类型版本、存储加密等配置时。先按本页定稿，再创建项目。产品入口见[MaxCompute 产品指引](knowledge://clouds/aliyun/products/maxcompute/maxcompute.md)；命名约束与组建方式见[项目与角色的组建和引用](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)。

## 结论：仅 IP 白名单允许更新

[官方 Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)对每个属性逐项标注「允许更新」：

- **是**：仅 `IpWhiteList`。
- **否**：`Name`、`Comment`、`ChargeType`、`DefaultQuota`、`SupportSchemaLevels`，以及名为 `Properties` 的属性整体——含其全部子字段 `SqlMeteringMax`、`TypeSystem`、`RetentionDays`、`Encryption`、`AllowFullScan`、`EnableDecimal2`。

这意味着计费方式、默认配额、数据类型版本、存储加密等是**创建时决策**：项目建成后修改模板再更新栈，不能据此切换计费或开启加密。不要把「模板可以改」当成「配置能生效」，否则会在变更规划里排出无法落地的步骤。

## 创建前核对清单（按决策分组）

以下配置除 `IpWhiteList` 外均标注不允许更新，逐项与使用方确认后再创建：

1. **计费与配额**：`ChargeType`（String）选预付费 `Prepaid` 或后付费 `Postpaid`（官方文档口径取值）；schema 的 `AllowedValues` 也接受 `PrePaid`、`PostPaid`、`PayAsYouGo`、`Subscription` 等别名，两种拼写都能通过本资源的校验，不必为选拼写去比对其他产品资源的计费枚举。完整集合以本资源官方 schema 为准，它只是服务端接受集，用于核对取值合法性；参数是否声明 `AllowedValues` 见下方接线节。`DefaultQuota`（String）指定默认计算 quota，官方定义为 String，不要因「配额」语义改用 Number；创建前确认目标 Quota 可用。两者决定成本模型与可用算力，创建后不能经模板更新切换。
2. **数据语义与兼容性**：`Properties.TypeSystem`（String）数据类型版本，文档列出 `1`（1.0 版本）、`2`（2.0 版本）、`hive`（hive 兼容类型），完整定义以官方资源文档为准；`Properties.EnableDecimal2`（Boolean）是否开启 Decimal 2.0，与数据类型版本一并定稿；`SupportSchemaLevels`（Boolean）是否支持 schema 层级，官方默认 `false`，需要时创建前显式设 `true`。这些影响 SQL 行为与上下游兼容性，创建前确认。
3. **安全与治理**：`Properties.Encryption`（Map）存储加密，子字段为 `Enable`（Boolean，是否启用）、`Algorithm`（String，加密算法名称，官方示例为 SHA1，仅是常见示例、不是完整枚举）、`Key`（String，算法密钥名称）；`Properties.AllowFullScan`（Boolean）是否允许全表扫描；`Properties.SqlMeteringMax`（Integer）SQL 消费限制；`Properties.RetentionDays`（Integer）备份数据保留天数。是否加密、是否限扫在创建后无法经模板更新补开。
4. **标识与备注**：`Name`（命名 pattern 见[组建专题](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)，创建后不可改名）与 `Comment`（String，项目备注），同样创建后不可更新，定稿后再写入。

## 建成后还能调整什么

- 官方主属性表中仅 `IpWhiteList` 标注允许更新，可经更新模板调整 IP 白名单。
- `IpWhiteList` 的子字段为 `IpList`（String，IP 白名单）与 `VpcIpList`（String，VPC IP 白名单列表）。注意官方子字段表中这两项的「允许更新」列均为否，摘录未解释其与主表「是」的关系；以资源级结论为主要依据，调整白名单前查官方完整定义确认生效口径，不据此推断具体更新行为。
- 官方摘录未给出修改不可更新属性时栈更新的失败表现（报错、忽略还是替换资源），不要臆断。
- 锁定配置需要换成另一套取值时，按**新建项目**规划，而不是改原项目的模板：`Name` 同样不允许更新，原项目上既不能改名也不能切换计费/加密。下游 Role 仅通过 `ProjectName` 关联项目，项目换了就要同步把 `ProjectName` 指向新项目名并重新定义授权；数据与权限的迁移路径查官方产品文档，不要假设模板更新会自动完成。

## 外部输入接线易错点

- 参数类型遵循资源属性定义：map 属性（`IpWhiteList`、名为 `Properties` 的属性、Role 的 `Acl`/`Policy`）用 `Json` 参数整体接入，不要当字符串拆分；Integer 属性（`Properties.SqlMeteringMax`、`Properties.RetentionDays`）用 `Number`；String 属性（含 `DefaultQuota`）用 `String`。
- **「必填参数」的写法是省略 `Default`，不是声明 `Required` 字段**：调用方说「必填参数」「无默认值」「须传值」等业务措辞，要求的是取值行为——不设 `Default`，创建栈时未传值且无默认值 ROS 即报错，无需任何附加字段；这类措辞不是、也不暗示对 `Required` 字段的明确要求。官方明确 `Required` 仅在前端表单体现必填展示，「并不影响参数的验证」，加写与否都不改变参数必填性（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。只有调用方点名 `Required` 字段本身（如「添加 `Required` 字段」「`Required` 设为 true」）才写它；在「仅使用要求的字段、不另加」约束下自行补写 `Required: true` 即未要求的多余参数字段，不要因「常见模板都带这个字段」而加写。写完参数后逐个回读：除 `Type` 与调用方点名的字段（取值限制对应 `AllowedValues`、隐藏回显对应 `NoEcho` 等）外不保留其他字段，见到未点名的 `Required` 即删除。
- 参数 `AllowedValues` 只在调用方于本次需求文本中**为该参数明确列出允许取值**时才写。「指定的取值限制用 AllowedValues」这类概括性指令只规定写法，不是已存在取值限制的证据；需求文本里找不到针对该参数的取值清单，就是未指定限制，不得反推「原始需求可能限制过」而自行补写。资源文档与 schema 的取值枚举不是参数限制：`ChargeType` 官方文档只列 `Prepaid`/`Postpaid` 两种拼写，而本资源 schema 还接受 `PayAsYouGo`、`Subscription`、`PrePaid`、`PostPaid` 等别名，把文档两值抄成参数 `AllowedValues` 等于把部分枚举当校验白名单，会拒绝资源本身接受的合法输入，也构成未要求的多余参数字段。文档取值与 schema `AllowedValues` 只用于核对取值合法性与说明约束。自查信号：每个带 `AllowedValues` 的参数都要能指向调用方需求中为该参数明确列出的取值清单；唯一来源若是资源文档、schema 或本知识库，删除该字段（完整接受集见[官方 Project 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)）。
- 每个属性绑定调用方明确指定的参数：专用上游参数只接入其指定属性（如白名单专用参数接 `IpWhiteList`），不得挪作其他资源或属性的输入，也不要在已指定专用参数时为该属性另设参数；其余参数的命名按调用方明确规则逐字保留。逐资源核对参数与属性的对应关系及下游引用，避免把其他属性或资源的输入（如 Role 的 `RoleName`）误接为项目名或项目属性。
- 资源逻辑 ID 由模板声明方定义、在模板内唯一，与 ROS 类型名无关，不要把类型末段当作资源名；资源键、按逻辑 ID 派生的参数名、`Fn::GetAtt` 目标与 `Condition` 挂载须逐项核对指向同一逻辑 ID（[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)）。
- 敏感输入可按调用方要求设置 `NoEcho` 隐藏回显；不用输入参数的回显替代资源返回值。
- 调用方以文字明确指定的资源模式、版本或规格，必须落实到对应 ROS 属性，即使等于服务默认值也显式写入；未要求的可选属性不主动补写默认值。
- 下游读取创建结果时引用资源实际返回的属性（Project 文档输出仅 `Name`，取项目名用 `Fn::GetAtt`）；条件创建的资源，其输出挂与该资源相同的 `Condition`。
- 条件函数比较的是取值，不是名字：`Fn::Equals` 等条件函数把裸字符串当字面量，要比较某参数的取值，操作数必须写 `{"Ref": "<参数名>"}`；把参数名直接写成字符串，比较的是两段字面文本，与参数实际取值无关，条件判断随之整体失效。调用方明确指定条件函数与操作数顺序时逐项照写，「参数引用」指 `Ref` 表达式而不是参数名字符串（[Fn::Equals 函数](https://help.aliyun.com/zh/ros/user-guide/function-equals)）。

## 资源依赖与易错边界

- 上述配置都挂在 `ALIYUN::MaxCompute::Project` 资源上，随项目创建一次性定稿；Role 等下游资源不承载这些配置，改 Role 模板不会影响项目级设置。
- 名为 `Properties` 的属性完整路径是 `Resources.<逻辑ID>.Properties.Properties`，勿与资源级 `Properties` 对象混淆；把子字段写错层级会导致配置不生效或校验失败。
- 把 `TypeSystem`、`Encryption` 等当作可后期开关，是错误变更规划的常见来源；规划「先建项目、后开加密/换计费」的方案前，先回到本页的允许更新结论。
- 把需求里的「必填参数」读成「声明 `Required` 字段」，给全部参数加 `Required: true`：必填由「无 `Default`」保证，`Required` 仅前端显示；除非调用方点名该字段，否则它是多余字段，判定口径见上方接线节。
- 凭 API/SDK 参数推断 `IpWhiteList`、`Properties`、`Encryption` 的嵌套子字段：以官方资源 schema 为准。

完整属性定义与嵌套语法见[官方 Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)。
