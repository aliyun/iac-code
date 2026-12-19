# 注册与变更 PAI 签名

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PAIPlugin::Signature` 用于注册签名（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)）。本页处理两类业务：首次注册签名；团队已注册签名、收到审阅建议后想修改签名名称或申请说明；并排查把业务属性误接部署开关、其他资源输入或返回值的配置错误。它不覆盖审核流程、失败码、审核状态或栈更新后的具体处理方式；这些内容当前官方摘录未提供，按文末入口核对，不推断。

## 最短查阅路径

调用方已明确使用 `ALIYUN::PAIPlugin::Signature`，且业务是首次注册或排查字段/参数绑定时，产品主入口＋本页即为完整查阅清单：先分流，再按字段边界写资源声明并绑定参数，最后用 `Fn::GetAtt` 读取所需返回属性。资源字段的必填性、类型、允许更新标注与返回属性集合以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)为准；参数的必填语义以[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)为准。已在本页核对的字段无需重复外查。除下列三类外，不需要再读取 DSW、工作空间、成员专题或通用 ROS 语法页：

1. 既有签名的实际变更路径，查 PAI 官方文档；
2. 误用其他 PAI 资源字段，读对应专题；
3. 本页未覆盖的字段、资料冲突或运行时取值，读[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，重试与缺失处理按该页执行。

## 先分流：首次注册还是既有签名变更

1. **首次注册**：业务尚无既有签名、需要由资源栈提交注册时，使用 `ALIYUN::PAIPlugin::Signature`。它是创建/注册资源，不是只读数据源；不要为查询既有签名把它改成数据源类型。当前资料未提供签名数据源，未提供不等于证明不存在，需要查询时先核官方资源目录。
2. **既有签名要改名称或申请说明**：先确认目标签名已经注册。官方资源页标注 `Name` 与 `Description` 均不允许更新，因此不能把「修改原资源属性后更新栈」默认当作已更新既有签名，也不能默认它会重新送审、触发重审、替换资源或报错；这些栈行为与审核结果均未核实。实际变更路径须另核官方资料，未核实前保留未知。
3. **只是读取审阅建议或注册结果**：优先核对已有输出或官方查询路径，不要通过再次注册同一签名来「刷新」结果。当前资料未提供签名的只读查询资源与刷新策略，不套用 `DATASOURCE::PaiDswApi::Instance` 的数据源结论。

## 字段与更新边界

官方属性表给出：

| 属性 | 类型 | 必填性 | 允许更新 | 语义 |
| --- | --- | --- | --- | --- |
| `Name` | `String` | 必填 | 否 | 签名名称 |
| `Description` | `String` | 可选 | 否 | 申请说明 |

- 首次注册时必须提供 `Name`；`Description` 按业务是否需要申请说明提供，不因可选而主动虚构默认值。
- 两个字段均不允许更新。已注册签名要改名称或申请说明时，不能依据本页推断「改模板即原地生效」；同批变更也不要套用 DSW 实例中 `ImageUrl`、`EcsSpec` 允许更新的结论。
- 官方摘录未给出 `Name` 的命名模式、长度或取值枚举，也未给出 `Description` 的长度与格式约束；需要这些校验时查官方资源定义，不把常见示例写成白名单。

## 参数声明与绑定边界

- 调用方要求“无默认值的必填参数”时，承载 `Name`（或调用方明确要求参数化的 `Description`）的参数声明 `Type: String` 且不设 `Default`：无默认值即必填，创建栈未传值时 ROS 报错；`Required` 仅是控制台/前端的必填展示提示，不参与校验也不决定必填性，仅当调用方明确点名该字段或其展示行为时才添加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 调用方限定“仅使用要求的字段”时，不补参数级 `Description`、`Label`、`AllowedValues`、`AllowedPattern`、`NoEcho`、`AssociationProperty` 等字段；资源未提供枚举或格式约束时，不把常见示例写成白名单。就 `Name`、`Description` 两个资源属性而言均为 `String`，不存在需要按调用方规则对 `Json` 参数开启 `NoEcho` 的场景，也不要把其他资源的 `Json` 输入误挂到签名属性上。

## 输出解读

`Fn::GetAtt` 可返回：

| 输出 | 含义 |
| --- | --- |
| `Id` | 签名 ID |
| `Name` | 签名名称 |
| `Description` | 申请说明 |
| `Reason` | 审阅建议 |
| `CreatedTime` | 创建时间（UTC+8） |

- `Id` 是签名 ID，不是 DSW 实例 ID、工作空间 ID 或成员 ID；不要用 PAI 其他资源的 ID 语义接下游引用。
- 需要输出签名 ID 时，用 `Fn::GetAtt` 指向该资源在 `Resources` 下声明的逻辑 ID，并取 `Id`；不要用 `Name`、模板参数或资源逻辑 ID 替代返回值。
- `Reason` 只是审阅建议，不是失败码、审核状态或必然要求的重审动作；不要把它解析成状态机或用它推断审核通过/拒绝。
- `CreatedTime` 的时区为 UTC+8，比较时间或记录创建时间时先统一时区口径。
- 官方资源页只给出 `Fn::GetAtt` 返回属性；`Ref` 的返回语义未提供，不预设其返回签名 ID。

## 配置排查：属性绑定与误用另一资源输入

按「属性语义 → 参数绑定 → 下游引用」逐项核对，不要只看模板能否解析：

- **既有签名变更误判**：已注册签名要改名称或申请说明时，先确认不是直接改 `Name`/`Description` 原值后就以为既有签名已更新或已重新送审；官方标注两者不允许更新，实际栈行为与审核结果未知。
- **业务属性不接部署开关**：`Name` 承接签名名称，`Description` 承接申请说明，取值应来自对应业务参数。是否创建该资源由模板条件表达，开关类参数的取值不属于这两个属性；发现误接时先改回业务参数，条件写法按通用 ROS 模板规范核对，本页不展开。
- **逐项核对绑定与参数声明**：核对每个属性实际引用的参数、参数语义是否对应本属性、其余参数各自服务的用途；不要因参数同在一个模板就互换引用。参数声明范围见上文「参数声明与绑定边界」；官方仅定义 `Name`、`Description` 两个属性且均为 `String`，对应模板参数类型按 `String` 声明。
- **检查是否误用另一资源的输入**：签名资源没有 DSW 实例、工作空间或成员字段；`EcsSpec`、`ImageUrl`、`WorkspaceId`、`UserId`、`Roles` 等输入属于其他 PAI 资源。这些参数出现在签名属性里时，先回对应资源专题核对调用方式（DSW 实例与工作空间字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)，成员字段见[管理 PAI 工作空间成员](knowledge://clouds/aliyun/products/pai/manage-workspace-members.md)），再修正绑定。
- **下游引用错误**：输出取值或引用错误时，按上方「输出解读」核对本资源官方列出的返回属性与 `Id` 语义；不要从 DSW 实例、工作空间或成员资源的输出语义推断。

## 与其他 PAI 资源的边界

- 该类型用于签名注册，不创建 DSW 实例、工作空间或成员，也不表达这些资源的管理权限。官方资源定义未给出它与 `ALIYUN::PaiDswApi::Instance`、`ALIYUN::PAI::Workspace`、`ALIYUN::PAI::Member` 的依赖关系；不要从 DSW 字段或工作空间字段推断签名配置。
- 已注册签名与首次注册属于不同业务状态：前者先核对既有签名的实际变更路径，后者才进入本资源的创建/注册字段。
- 未知项保持未知：失败码、审核状态、不允许更新后的实际栈行为、重审/替换/报错结果、既有签名的官方修改路径，当前资料均未提供；不要用 DSW、工作空间或成员的更新边界替代。

## 回读检查

交付或排查签名相关配置时，至少回读：`Name` 是否必填且已提供且来自业务参数而非部署开关或其他资源输入；`Description` 是否可选；二者是否均不允许更新；参数是否按调用方限定只保留要求的字段且不设 `Default`，是否误用 `Required` 表达必填；`Id` 是否解释为签名 ID；`Reason` 是否仅解释为审阅建议；既有签名变更路径是否仍标注为未核实。若结论把替换、报错、重审或审核结果写成必然行为，须改为未知并给出官方查询入口。

## 官方核对入口

- [ALIYUN::PAIPlugin::Signature 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)：字段必填性、允许更新标注、返回属性与完整语法示例。
- [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：参数类型、`Default` 与 `Required` 的实际语义。
- [PAI 官方文档](https://help.aliyun.com/zh/pai/)：签名审核流程、既有签名的产品操作路径、失败码与审核状态如需使用，先在此核对；当前摘录未提供这些细节。
