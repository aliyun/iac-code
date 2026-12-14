# 创建与复用 DataHub 项目和主题

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录形态、`RecordSchema`、`Lifecycle` 与 `ShardCount` 的选择见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。字段与输出约束取自 [Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)及 `GetResourceType` 属性摘要。

## 何时采用

- 链路适配未确认（上游采集端、下游消费或分发目标未核实）：先按[DataHub 项目适用场景与上下游链路适配](knowledge://clouds/aliyun/products/datahub/project-scenario-fit.md)判断，再回到结构性选择。
- 新建一整套流式数据接入：同栈先建 `ALIYUN::DATAHUB::Project`，再在其下创建 `ALIYUN::DATAHUB::Topic`。
- 已有项目（其他栈或手工创建）继续接入新主题：只声明 Topic，用参数或字面量传入真实项目名，不为“同栈”重建 Project。纳管存量项目或改存量名称/描述的迁移决策与既有项目保护见[项目迁移专题](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- 只需要项目容器、暂不建主题：单独创建 Project；Project 不依赖 Topic。
- 主题已建成需扩容、延长保存期或修正属性：属建成后变更，全部 Topic 属性官方标注不允许更新，分流与核实见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

## 必填字段与取值约束

- `ALIYUN::DATAHUB::Project` 必填 `ProjectName`、`Comment`，官方定义对两者均标注不允许更新；存量项目处置见上方链接的迁移专题。`ProjectName` 长度 3–32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（`GetResourceType` 摘要 “Beginning with characters” 更宽松，首字符仍按资源定义的小写英文字母校验，不放行大写开头）；`Comment` 官方资源定义为 3–1024 字节（`GetResourceType` 摘要仅给出上限 1024，下限以官方资源定义为准）。
- 创建 Project 前确认目标地域在官方支持地域内；地域列表与迁移前核对项见迁移专题。
- `ALIYUN::DATAHUB::Topic` 必填 `ProjectName`、`TopicName`、`RecordType`、`Comment`。`ProjectName` 必须与目标项目的真实项目名一致，并满足上述项目命名约束；`TopicName` 长度 3–64，以字母开头且仅允许字母、数字、下划线（摘要未细化首字符大小写，精确校验以官方 Topic 定义为准，不要把 Project 的小写开头约束推广到 TopicName）；`RecordType` 仅允许 `TUPLE` 或 `BLOB`。
- Topic 的 `Comment` 必填，官方 Topic 定义标注长度 3–1024 个字符（`GetResourceType` 摘要未列出，以官方定义为准）。计数单位不同：Project `Comment` 按字节、Topic `Comment` 按字符，不要互相套用；中文等多字节描述在 Project 侧按字节核算。参数层长度校验的计数单位未被现有资料覆盖，需精确收敛时先查官方参数规范与资源定义。
- `RecordSchema` 的有无由 `RecordType` 决定：`TUPLE` 必须提供，`BLOB` 不传；写法边界见记录类型专题。
- 同名属性与输入不要跨资源套用：`ProjectName` 在 Project 中是新建项目自身的名称，在 Topic 中是归属项目名；Project 的输入只有 `ProjectName`、`Comment`，`TopicName`、`RecordType`、`RecordSchema`、`Lifecycle`、`ShardCount` 属 Topic，写进 Project 即为误用另一资源的输入。输出同样按资源分别核对，见下方白名单。
- 每个资源显式写出 `Properties`，必填属性不得省略；约束作用于属性最终取值，字面量或 `Ref` 引用同样生效。参数层校验只能对齐官方已核实约束，不得收窄字符集或放宽长度；`MinLength`/`MaxLength`/`AllowedPattern`/`AllowedValues` 写法见传参决策。参数类型与属性类型对齐：String 属性（如 `Comment`、`TopicName`）用 String 参数，`ShardCount`、`Lifecycle` 等整数属性用 Number，对象/列表类属性用 Json。业务属性绑定对应业务参数，不要误绑仅控制创建条件的开关类参数，否则开关取值会写入描述等业务字段；回读逐个属性核对 `Ref` 目标与参数用途一致。

## 项目来源、依赖与输出引用

- 资源逻辑 ID 以调用方明确绑定为准，按位置解析：“<标识> 对应 <产品> 的 <资源>”里，“对应”前的主语才是 `Resources` 下的逻辑 ID；“产品的”之后的资源名只与产品一起确定 `Type`，不是逻辑 ID。自检：逻辑 ID 若恰好等于类型短名（如 `Project`）而绑定句主语是另一标识，即误读绑定，参数前缀与 `Fn::GetAtt` 目标会级联出错。主语标识也不要误读为输出名或 `Outputs` 的导出字段——官方 ROS Outputs 语法仅含输出标识与 `Description`/`Condition`/`Value`/`Label`，无跨栈导出字段（[Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 复用已有项目：Topic 的 `ProjectName` 填符合约束的字面量或 String 参数引用（如 `{"Ref": "<参数名>"}`）。填的是项目名称值，不是 Project 的逻辑 ID；取值须与目标项目 `ProjectName` 一致，拼写或默认值漂移会创建失败或挂错项目。
- 同栈创建：Topic 的 `ProjectName` 引用 Project 的可用输出即建立隐式依赖，ROS 先创建被引用的 Project。最短局部片段（占位符非实际取值）：

```json
"ProjectName": {"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}
```

- `Fn::GetAtt` 只能取已声明资源的合法输出属性：Project 可取 `ProjectName`；Topic 可取 `ProjectName`、`TopicName`。该白名单只适用于这两类创建型资源，不得推广到其他 DataHub 类型；只读查询类返回属性另有定义，现有资料未覆盖 DataHub 的查询类型，需要时查官方资源目录，不要套用创建型输出。跨资源传递项目名优先使用上述输出，不要把 Project 逻辑 ID 当作项目名。读取资源的某个返回属性时，输出用 `Fn::GetAtt` 取该属性，不得直接 `Ref` 资源自身或以输入参数回显替代，同值也不得替代。
- 无属性引用但需保证创建顺序时，在 Topic 上显式声明 `"DependsOn": "<Project逻辑ID>"`。`DependsOn` 只控制创建顺序，不表达项目归属；“无引用且缺 `DependsOn`”不是安全的并行创建。
- `Ref` 可引用已声明资源、参数或支持的 ROS 伪参数；`Fn::GetAtt` 不能把参数或伪参数当作被取属性的资源，两者目标集合不同，不得混用。这两类资源经 `Ref` 引用的返回值未被现有证据覆盖，需要时查官方 schema，不猜测。
- 资源与输出可挂 `Condition` 按条件创建；调用方要求“仅在条件成立时启用资源与输出”时两者挂同一 `Condition`，条件函数与操作数顺序按调用方明确指定书写，即使等价写法也合法。输出引用受条件控制的资源时同样挂相同 `Condition`，避免引用未创建的资源；条件函数细节见[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数与输出的展示元数据（`Label`、`Description`、`Console.` 前缀）仅在调用方明确要求或允许时补充。调用方“仅用指定字段/不另加元数据”的限制覆盖参数与输出的 `Description`/`Label`，不只指资源级 `Metadata` 段；共享参数规范的通用推荐不构成许可。不得以“仍合法可部署”“无害”或猜测检查项为由加字段，交付前按调用方字段范围逐项核对参数与输出。

## 传参决策

- 未单独命名的参数按“逻辑 ID+属性原名”拼接命名，逻辑 ID 取调用方明确绑定值；`Ref`/`Fn::GetAtt`/`DependsOn` 的资源目标用同一逻辑 ID。逻辑 ID 错误的模板仍可能合法可部署；回读按“逻辑 ID → 参数名 → 属性绑定 → 输出引用”逐项核对。
- 用户未要求或业务不需要的可选属性不补默认值，也不提升为必填。
- 必填参数以不设置 `Default` 表达，用户未传值时由 ROS 报错拦截。官方参数语法的 `Required` 字段仅影响控制台展示、不参与验证（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；调用方未要求时不添加 `Required: true`，也不把该字段当校验手段。
- 名称类参数的校验不得窄于上文官方字符集：把 `ProjectName` 的 `AllowedPattern` 收窄成“仅小写字母、数字、下划线”会拒绝含大写字母的合法存量项目名。对齐官方长度与字符集的一种写法是 `^[a-z][A-Za-z0-9_]{2,31}$` 配合 `MinLength`、`MaxLength`；存量名被误判不合规的迁移后果见[项目迁移专题](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- `TopicName` 对齐写法如 `^[A-Za-z][A-Za-z0-9_]{2,63}$` 配合 `MinLength: 3`、`MaxLength: 64`；Topic `Comment` 参数长度按上文官方字符数约束对齐（参数层计数单位见上）；`RecordType` 参数用 `AllowedValues` 收敛到官方枚举或用户明确限定的子集。
- `AssociationProperty` 只用已确认取值，需确认取值或调用方要求参数元数据时查[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。名称、描述类自由文本参数无对应已确认项时不臆造取值，无法确认则省略并如实说明。

## 官方 schema 核对与瞬时失败

- 先按本页已核实约束（记录形态与容量另见记录类型专题）填写或修复草稿，必填属性与输出白名单已核实，不必再查元数据，元数据核对不是起草的前置条件。仅在本页未覆盖、存疑、疑似与官方冲突或调用方要求核对完整 schema 时才查 ROS 元数据（`GetResourceType`，`ResourceType` 取 `ALIYUN::DATAHUB::Project`、`ALIYUN::DATAHUB::Topic`，工具名与实参按会话实际 schema）；不要用 API/SDK 参数名推断 ROS 层级。
- 检索文档用 `aliyun_doc_search`，ROS 类目传 `category_id=28850`，其余实参按工具 schema 填写。检索到官方资源定义后再采用字段、枚举或约束；摘录只给部分取值时称为常见示例并链接官方完整定义，不得写成完整枚举或校验白名单。
- 元数据查询瞬时不可用等错误：短暂等待后原样重试同一调用一次，参数保持不变，不靠临时增删参数（如补 `version`）试探，不循环等待。仍失败即停止查询而非停止交付：退回本页已核实约束与用户明确给定值，照常完成并交付完整模板，未确认字段标注未核实并如实说明瞬时失败；元数据失败不是结束回合、不交付的理由，不得据此判定资源类型或 API 不受支持，也不得用记忆值替代官方约束。
- DNS 解析失败（name resolution）按会话离线处理：同一事实不换其他联网工具重复尝试，按上述离线退回。本目录官方 URL 只记录出处，不要求联网打开；离线退回不改变校验口径，未核实字段仍如实标注。
- 官方 schema 与本页约束冲突时以当前官方 schema 为准，并修正模板相关字段。

## 易错边界

- Topic 的 `ProjectName` 拼写与真实项目不一致、不满足项目命名约束，或误把逻辑 ID 当项目名，会导致创建失败或挂错项目。
- 同栈创建时既无属性引用也无 `DependsOn`，Topic 可能先于 Project 创建而失败。
- 混淆 Project `Comment`（字节）与 Topic `Comment`（字符）的计数单位，或把 `Ref` 与 `Fn::GetAtt` 的目标集合混用，会把错误约束带入模板。
- 条件资源与引用它的输出条件不一致，可能在资源未创建时解析输出。
- 离线结构与字段校验不等于云端部署验证；权限、库存、实际创建结果和运行时健康须另行确认。
