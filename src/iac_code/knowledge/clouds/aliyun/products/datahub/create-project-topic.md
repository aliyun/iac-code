# 创建与复用 DataHub 项目和主题

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录形态、`RecordSchema`、`Lifecycle` 与 `ShardCount` 的选择见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。字段与输出约束取自 [Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)及 `GetResourceType` 属性摘要。

## 何时采用

- 新建一整套流式数据接入：同栈先建 `ALIYUN::DATAHUB::Project`，再在其下创建 `ALIYUN::DATAHUB::Topic`。
- 已有项目（由其他栈或手工创建）继续接入新主题：只声明 Topic，用参数或字面量传入真实项目名，不为了满足“同栈”而重建 Project。纳管存量项目、或需修改存量项目名称/描述时的迁移决策与既有项目保护见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- 只需要项目容器、暂不建主题：单独创建 Project；Project 不依赖 Topic。
- 主题已建成、需要扩容、延长保存期或修正属性：属于建成后变更而非创建时选型，全部 Topic 属性官方标注不允许更新，分流与核实步骤见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

## 必填字段与取值约束

- `ALIYUN::DATAHUB::Project` 必填 `ProjectName`、`Comment`，官方定义对两者均标注不允许更新；存量项目处置见上方链接的迁移专题。`ProjectName` 长度 3–32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（`GetResourceType` 摘要的英文描述 “Beginning with characters” 更宽松，首字符仍按资源定义的小写英文字母约束校验，不据此放行大写开头）；`Comment` 官方资源定义为 3–1024 字节（`GetResourceType` 摘要仅给出上限 1024，下限以官方资源定义为准）。
- 创建 Project 前确认目标地域在官方资源定义列出的支持地域内；地域列表与迁移前核对项见迁移专题。
- `ALIYUN::DATAHUB::Topic` 必填 `ProjectName`、`TopicName`、`RecordType`、`Comment`。`ProjectName` 必须与目标项目的真实项目名一致，并满足上述项目命名约束；`TopicName` 长度 3–64，以字母开头且仅允许字母、数字、下划线（官方摘要未细化首字符大小写，精确校验以官方 Topic 定义为准，不要把 Project 的小写开头约束推广到 TopicName）；`RecordType` 仅允许 `TUPLE` 或 `BLOB`。
- Topic 的 `Comment` 必填，官方 Topic 资源定义标注长度 3–1024 个字符（`GetResourceType` 摘要未列出该约束，以官方资源定义为准）。注意计数单位不同：Project 的 `Comment` 按字节计，Topic 的 `Comment` 按字符计，两者不要互相套用；中文等多字节描述在 Project 侧须按字节核算。参数层长度校验的计数单位未被现有资料覆盖，需要精确收敛时先查官方参数规范与资源定义。
- `RecordSchema` 的有无由 `RecordType` 决定：`TUPLE` 必须提供，`BLOB` 不传；写法边界见记录类型专题。
- 每个资源显式写出 `Properties`，必填属性不得省略；以上约束作用于属性最终取值，取值来自字面量或 `Ref` 参数引用时同样生效。名称经参数传入时，参数可用 `MinLength`、`MaxLength`、`AllowedPattern` 对齐属性约束，`RecordType` 可用 `AllowedValues` 收敛枚举；校验只能对齐官方已核实约束，不得收窄字符集或放宽长度。参数类型与属性类型对齐：String 属性（如 `Comment`、`TopicName`）用 String 参数，`ShardCount`、`Lifecycle` 等整数属性用 Number，对象/列表类属性用 Json。业务属性应绑定对应的业务参数，不要误绑仅用于控制创建条件的开关类参数，否则开关取值会被写入描述等业务字段；回读时逐个属性核对 `Ref` 目标与参数用途一致。

## 项目来源、依赖与输出引用

- 复用已有项目：Topic 的 `ProjectName` 可为符合约束的字面量，或引用 String 参数（如 `{"Ref": "<参数名>"}`）。这里填的是项目名称值，不是 Project 的 ROS 逻辑 ID；取值必须与目标项目的 `ProjectName` 一致，拼写或参数默认值漂移会导致创建失败或挂错项目。
- 同栈创建：Topic 的 `ProjectName` 引用 Project 的可用输出，自动建立隐式依赖，ROS 先创建被引用的 Project。最短局部片段（占位符非实际取值，非完整模板）：

```json
"ProjectName": {"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}
```

- `Fn::GetAtt` 只能取已声明资源的合法输出属性：Project 可取 `ProjectName`；Topic 可取 `ProjectName`、`TopicName`。该白名单只适用于这两类创建型资源，不得推广到其他 DataHub 资源类型；只读查询类资源的返回属性另有定义，现有资料未覆盖 DataHub 的查询类型，需要时查官方资源目录，不要把创建型输出套用到查询型资源。跨资源传递项目名优先使用上述输出，不要把 Project 逻辑 ID 当作项目名。
- 无属性引用但仍需保证创建顺序时，在 Topic 资源上显式声明 `"DependsOn": "<Project逻辑ID>"`。`DependsOn` 只控制创建顺序，不表达项目归属；也不要把“无引用且缺 `DependsOn`”当作安全的并行创建。
- `Ref` 可引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 不能把参数或伪参数当作被取属性的资源，两者合法目标集合不同，不得混用。这两类资源经 `Ref` 引用时的返回值未被现有证据覆盖，需要时查官方 schema，不猜测。
- 资源与输出可挂 `Condition` 实现按条件创建；输出引用受条件控制的资源时，输出应使用相同 `Condition`，避免引用未创建的资源；条件函数细节见[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 输出与参数的展示元数据（`Label`、`Description`、应用访问链接 `Console.` 前缀）以调用方要求为准，仅在调用方要求或允许补充时适用；调用方限定仅使用指定字段时，参数与输出只写要求的字段，不主动补 `Description`/`Label`。输出取值仍按上方白名单经 `Fn::GetAtt` 读取，不因展示元数据的增减而改变。

## 传参决策

- 用户未要求或业务不需要的可选属性不主动补默认值，也不要提升为必填。
- 必填参数通过不设置 `Default` 表达：无默认值的参数在用户未传值时由 ROS 报错拦截。官方参数语法中的 `Required` 字段仅影响控制台前端展示、不参与参数验证（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；调用方限定仅使用指定字段时，不要为表达“必填”而额外添加 `Required: true`，也不要把该字段当作校验手段。
- 名称类参数的校验不得窄于上文官方字符集：把 `ProjectName` 的 `AllowedPattern` 收窄成“仅小写字母、数字、下划线”会拒绝含大写字母的合法存量项目名。对齐官方长度与字符集的一种写法是 `^[a-z][A-Za-z0-9_]{2,31}$` 配合 `MinLength`、`MaxLength`；存量名被误判不合规的迁移后果见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- `TopicName` 对齐写法如 `^[A-Za-z][A-Za-z0-9_]{2,63}$` 配合 `MinLength: 3`、`MaxLength: 64`；Topic `Comment` 参数长度按上文官方字符数约束对齐（参数层计数单位见上）；`RecordType` 参数用 `AllowedValues` 收敛到官方枚举或用户明确限定的子集。
- `AssociationProperty` 只能使用已确认取值，需要确认具体取值或调用方要求参数元数据时查[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；调用方限定仅使用指定字段、未要求元数据时按调用方约束只写指定字段，不必为补元数据而通读该规范。DataHub 名称和描述类自由文本参数在已确认表中无对应项时，不要为满足通用规范而臆造取值；无法确认时省略该字段，并如实说明未确认。

## 官方 schema 核对与瞬时失败

- 先按本页已核实的约束（涉及记录形态与容量时加记录类型专题）填写或修复草稿，这些字段不必逐个再查元数据。只有本页未覆盖、存疑、与官方疑似冲突，或调用方要求核对完整 schema 时，才调用 ROS 元数据；不要用 API/SDK 参数名推断 ROS 层级：

```text
aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::DATAHUB::Project"})
aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::DATAHUB::Topic"})
```

- 需要检索文档时调用 `aliyun_doc_search`，ROS 类目传 `category_id=28850`；其余实参按工具 schema 和检索目标填写。检索到官方资源定义后再采用字段、枚举或约束；摘录只给出部分取值时称为常见示例并链接官方完整定义，不得写成完整枚举或校验白名单。
- 元数据查询出现服务瞬时不可用等错误时，短暂等待后原样重试同一调用一次：参数保持不变（`params.ResourceType` 等按工具 schema 传），不要靠临时增删参数（如补 `version`）试探，也不要在一次重试后继续循环等待。仍失败则停止重试，退回本页已核实约束和用户明确给定值，把未确认字段标注为未核实并如实说明瞬时失败。不得据此判定资源类型或 API 不受支持，也不得用记忆值替代官方约束。
- 出现 DNS 解析失败（name resolution）时按当前会话离线处理：对同一事实不必再换用其他联网工具重复尝试（如文档检索失败后改抓同一官方页面），直接采用本目录已核实约束与用户明确给定值。本目录引用的官方 URL 只记录出处，不要求联网打开；离线退回不改变校验口径，未核实字段仍如实标注。
- 官方 schema 与本页约束冲突时，以当前官方 schema 为准，并修正模板中的相关字段。

## 易错边界

- Topic 的 `ProjectName` 拼写与真实项目不一致、不满足项目命名约束，或误把逻辑 ID 当项目名，会导致创建失败或挂错项目。
- 同栈创建时既无属性引用也无 `DependsOn`，Topic 可能先于 Project 创建而失败。
- 混淆 Project `Comment`（字节）与 Topic `Comment`（字符）的计数单位，或把 `Ref` 与 `Fn::GetAtt` 的目标集合混用，会把错误约束带入模板。
- 条件资源与引用它的输出条件不一致，可能在资源未创建时解析输出。
- 离线结构与字段校验不等于云端部署验证；权限、库存、实际创建结果和运行时健康须另行确认。
