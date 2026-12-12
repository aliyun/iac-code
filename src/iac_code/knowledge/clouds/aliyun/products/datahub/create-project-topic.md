# 创建与复用 DataHub 项目和主题

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录形态、`RecordSchema`、`Lifecycle` 与 `ShardCount` 的选择见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。字段与输出约束取自 [Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)及 `GetResourceType` 属性摘要。

## 何时采用

- 新建一整套流式数据接入：同栈先建 `ALIYUN::DATAHUB::Project`，再在其下创建 `ALIYUN::DATAHUB::Topic`。
- 已有项目（由其他栈或手工创建）继续接入新主题：只声明 Topic，用参数或字面量传入真实项目名，不为了满足“同栈”而重建 Project。纳管存量项目、或需修改存量项目名称/描述时的迁移决策与既有项目保护见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- 只需要项目容器、暂不建主题：单独创建 Project；Project 不依赖 Topic。

## 必填字段与取值约束

- `ALIYUN::DATAHUB::Project` 必填 `ProjectName`、`Comment`，官方定义对两者均标注不允许更新；存量项目处置见上方链接的迁移专题。`ProjectName` 长度 3–32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（`GetResourceType` 摘要的英文描述 “Beginning with characters” 更宽松，首字符仍按资源定义的小写英文字母约束校验，不据此放行大写开头）；`Comment` 官方资源定义为 3–1024 字节（`GetResourceType` 摘要仅给出上限 1024，下限以官方资源定义为准）。
- 创建 Project 前确认目标地域在官方资源定义列出的支持地域内；地域列表与迁移前核对项见迁移专题。
- `ALIYUN::DATAHUB::Topic` 必填 `ProjectName`、`TopicName`、`RecordType`、`Comment`。`ProjectName` 必须与目标项目的真实项目名一致，并满足上述项目命名约束；`TopicName` 长度 3–64，以字母开头且仅允许字母、数字、下划线（官方摘要未细化首字符大小写，精确校验以官方 Topic 定义为准，不要把 Project 的小写开头约束推广到 TopicName）；`RecordType` 仅允许 `TUPLE` 或 `BLOB`。
- Topic 的 `Comment` 官方摘要未给出长度上限：不要把 Project 的 1024 上限套用到 Topic，也不要自行推断上限；需要收敛 Topic 描述参数长度时先查官方定义。
- `RecordSchema` 的有无由 `RecordType` 决定：`TUPLE` 必须提供，`BLOB` 不传；写法边界见记录类型专题。
- 每个资源显式写出 `Properties`，必填属性不得省略；以上约束作用于属性最终取值，取值来自字面量或 `Ref` 参数引用时同样生效。名称经参数传入时，参数可用 `MinLength`、`MaxLength`、`AllowedPattern` 对齐属性约束，`RecordType` 可用 `AllowedValues` 收敛枚举。

## 项目来源、依赖与输出引用

- 复用已有项目：Topic 的 `ProjectName` 可为符合约束的字面量，或引用 String 参数（如 `{"Ref": "<参数名>"}`）。这里填的是项目名称值，不是 Project 的 ROS 逻辑 ID；取值必须与目标项目的 `ProjectName` 一致，拼写或参数默认值漂移会导致创建失败或挂错项目。
- 同栈创建：Topic 的 `ProjectName` 引用 Project 的可用输出，自动建立隐式依赖，ROS 先创建被引用的 Project。最短局部片段（占位符非实际取值，非完整模板）：

```json
"ProjectName": {"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}
```

- `Fn::GetAtt` 只能取已声明资源的合法输出属性：Project 可取 `ProjectName`；Topic 可取 `ProjectName`、`TopicName`，不得推广到其他 DataHub 资源类型。跨资源传递项目名优先使用上述输出，不要把 Project 逻辑 ID 当作项目名。
- 无属性引用但仍需保证创建顺序时，在 Topic 资源上显式声明 `"DependsOn": "<Project逻辑ID>"`。`DependsOn` 只控制创建顺序，不表达项目归属；也不要把“无引用且缺 `DependsOn`”当作安全的并行创建。
- `Ref` 可引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 不能把参数或伪参数当作被取属性的资源，两者合法目标集合不同，不得混用。这两类资源经 `Ref` 引用时的返回值未被现有证据覆盖，需要时查官方 schema，不猜测。
- 资源与输出可挂 `Condition` 实现按条件创建；输出引用受条件控制的资源时，输出应使用相同 `Condition`，避免引用未创建的资源。按共享规范，输出定义 `Label`，应用访问链接用 `Console.` 前缀；条件函数细节见[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 传参决策

- 用户未要求或业务不需要的可选属性不主动补默认值，也不要提升为必填。
- 名称类参数的校验不得窄于官方字符集：`ProjectName` 首字符是小写英文字母，其后允许大小写英文字母、数字与下划线；把 `AllowedPattern` 收窄成“仅小写字母、数字、下划线”会拒绝合法项目名，复用含大写字母的存量项目名时同样被拒。对齐 3–32 长度与该字符集的一种写法是 `^[a-z][A-Za-z0-9_]{2,31}$`，并配合 `MinLength`、`MaxLength`；存量名被误判不合规的迁移后果见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- `AssociationProperty` 只能使用已确认取值，先查[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。DataHub 名称和描述类自由文本参数在已确认表中无对应项时，不要为满足通用规范而臆造取值；无法确认时省略该字段，并如实说明未确认。

## 官方 schema 核对与瞬时失败

- 核对完整资源 schema 时优先调用 ROS 元数据，而不是用 API/SDK 参数名推断 ROS 层级：

```text
aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::DATAHUB::Project"})
aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::DATAHUB::Topic"})
```

- 需要检索文档时调用 `aliyun_doc_search`，ROS 类目传 `category_id=28850`；其余实参按工具 schema 和检索目标填写。检索到官方资源定义后再采用字段、枚举或约束；摘录只给出部分取值时称为常见示例并链接官方完整定义，不得写成完整枚举或校验白名单。
- 元数据查询出现 DNS 解析失败、暂时不可用等瞬时错误时，短暂等待后原样重试同一调用一次；仍失败则退回本页已核实约束和用户明确给定值，并把未确认字段标注为未核实。不得据此判定资源类型或 API 不受支持，也不得用记忆值替代官方约束。
- 官方 schema 与本页约束冲突时，以当前官方 schema 为准，并修正模板中的相关字段。

## 易错边界

- Topic 的 `ProjectName` 拼写与真实项目不一致、不满足项目命名约束，或误把逻辑 ID 当项目名，会导致创建失败或挂错项目。
- 同栈创建时既无属性引用也无 `DependsOn`，Topic 可能先于 Project 创建而失败。
- 把 Project 的 `Comment` 上限套用到 Topic，或把 `Ref` 与 `Fn::GetAtt` 的目标集合混用，会把未核实约束带入模板。
- 条件资源与引用它的输出条件不一致，可能在资源未创建时解析输出。
- 离线结构与字段校验不等于云端部署验证；权限、库存、实际创建结果和运行时健康须另行确认。
