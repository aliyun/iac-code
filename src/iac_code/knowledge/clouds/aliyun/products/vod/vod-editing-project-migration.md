# 云剪辑工程配置迁移（ALIYUN::VOD::EditingProject）

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。本页处理云剪辑工程的创建、配置更新、更新后返回值核对与下游引用；批量只读查询已有工程见[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)，存储选型、接入、查询与存储替换保护分别见主入口链接的存储专题。调用方已明确工程由本栈新建或配置时，可直接用本页，不必再读[选型专题](knowledge://clouds/aliyun/products/vod/vod-editing-project-selection.md)。

## 何时采用

- 业务已确定使用点播，且需要由 ROS 栈创建和管理在线编辑项目：用 `ALIYUN::VOD::EditingProject`，不要用只读数据源或存储资源替代（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)）。
- 已上线的云剪辑工程由本栈管理，标题、名称或时间线需随栈调整：先按官方「允许更新」标注规划原地更新，保留原资源逻辑 ID 并修改属性；不要为改配置先删旧工程再建新工程。
- 下游需要引用工程本身：优先取 `EditingProjectId` 返回属性，不要把标题或工程名称当作稳定标识。
- 不适用：只需对象存储、接入存储、读取存储信息或编排实时直播时，分别使用 OSS、`ALIYUN::VOD::Storage`、VOD 存储数据源或视频直播资源；只读批量查询已有云剪辑工程用 `DATASOURCE::VOD::EditingProjects`，见[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)；仅把本栈数据源的 `Title` 过滤切到另一工程属查询条件变更，不是工程配置迁移，决策见该专题「查询目标迁移与既有工程保护」。本页的工程字段不能补这些资源的输入。
- 存储接入地址/类型变更与既有接入保护是另一类问题，见[点播存储配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)；各资源的必填性、可更新性与返回属性按自身资源定义核对。

## 字段、返回值与依赖

[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)标注的配置属性与更新语义：

- `Title`：String、必填、允许更新，是云剪辑工程标题。模板可绑定调用方明确提供的标题输入；`Title` 不是工程 ID，也不是存储标识。
- `EditingProjectName`：String、可选、允许更新，是在线编辑项目名称。调用方未要求时不要为「补齐配置」填示例值。
- `Timeline`：String、可选、允许更新，是云剪辑工程时间线；需要指定时传入 JSON 字符串，未指定时创建空时间线。摘录不完整，完整结构与示例查官方资源页，不把常见示例当校验白名单。

`Fn::GetAtt` 可返回 `EditingProjectId`、`EditingProjectName`、`Timeline`、`Title`、`CreateTime`、`ModifiedTime`；工程与存储数据源的返回属性集不同，下游引用前按各自资源定义核对。

- 资源定义未声明对存储接入资源的必填依赖；时间线引用的素材是否须先上传/转码、合成提交等后续链路，摘录未覆盖，以[点播产品文档](https://help.aliyun.com/zh/vod/)为准，不在本页推断。

## 输入绑定与下游引用

- `Title` 承接调用方输入时，按调用方明确指定的参数用 `Ref` 绑定；模板存在多个标题类参数时，逐个核对绑定目标、命名规则与下游引用，不因名称相似误用另一资源的输入。调整绑定后，原参数声明仍按模板要求保留，除非确认无引用且明确可移除。
- 必填输入只有 `Title`；`EditingProjectName` 与 `Timeline` 是可选属性，调用方未要求时不要为「补齐配置」把它们提升成无默认值的外部必填参数。
- **参数字段按调用方要求保持最小**：`Title` 承接外部输入时，绑定参数写 `Type: String` 且不设 `Default`，必填性由无默认值保证；`Required` 只是控制台表单标记、不参与参数验证，与 `Description`、`Label`、`AssociationProperty` 等元数据一样，调用方未明确要求时不追加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。参数命名与类型按调用方约定和资源定义填写。
- **同栈资源或 Outputs 引用工程**：用 `Fn::GetAtt` 取本资源的 `EditingProjectId`，既取得标识又形成资源间依赖；不要手写云端已存在的工程 ID 代替同栈引用。
- **输出工程元信息**：`EditingProjectId` 是稳定引用键；`Title` / `EditingProjectName` 便于人工识别，但会随配置更新而变化；`CreateTime` / `ModifiedTime` 只作核对和审计线索。
- **按环境启用工程**：工程资源与引用它的 Outputs 挂同一 `Condition` 并复用已有条件，避免条件关闭时留下悬空引用。条件函数的一般写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

最短局部片段（占位名替换为实际逻辑 ID）：

```json
"Value": { "Fn::GetAtt": ["<云剪辑工程逻辑ID>", "EditingProjectId"] }
```

## 更新规划：原地更新，不外推替换流程

- **可更新字段走配置更新**：`Title`、`EditingProjectName`、`Timeline` 均允许更新。调整已部署栈时修改同一资源的属性，不默认删旧建新，也不为此开启替换更新（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)）。
- **不要跨资源外推**：`ALIYUN::VOD::Storage` 的 `StorageLocation` / `StorageType` 不允许更新，其迁移才进入替换更新与既有资源保护流程（[存储迁移专题](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)）；工程配置不因存储字段不可更新而变成替换字段，工程的原地更新结论也不改写存储接入的替换要求。
- 更新已有栈前用更改集或 `PreviewStack` 预览（[PreviewStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）：确认计划为 `Action=Modify` 且 `Replacement=False`；`Replacement=Conditional` 执行时才确定是否替换，不能当作安全更新；预览成功不代表执行成功。若预览结果与官方「允许更新」标注冲突，先复核资源页与 `GetResourceType` schema，不要继续套用存储替换流程。

## 更新后返回值核对与误判排查

原地更新已有工程的 `Title`、`EditingProjectName` 或 `Timeline` 后，按官方资源页的 `Fn::GetAtt` 返回值分三类核对，不用「创建时间是否变化」判断更新成败。

- **稳定标识与依赖**：`EditingProjectId` 是工程 ID，供下游 `Fn::GetAtt` 引用；原地更新保留同一资源，引用目标不变；`Title`、`EditingProjectName` 会随配置变化，不作引用键。
- **配置是否按预期写入**：用返回的 `Title`、`EditingProjectName`、`Timeline` 比对本次目标值；取值来自参数时，先核对 `Ref` 绑定目标与实际生效取值（多个标题类参数或开关参数并存时逐个核对，不把开关取值当标题），仍不符先查绑定与参数取值，不直接判为写入失败。
- **时间字段**：`CreateTime` 是工程创建时间，原地更新只改配置、不重建工程，创建时间不变属预期，**不等于更新失败**；`ModifiedTime` 是上次修改时间，只用于理解最后一次修改，不证明配置内容正确。

按症状选择核对项：

1. **`CreateTime` 未变化**：预期现象，继续核对配置类返回值；不要据此删除重建，否则指向该逻辑 ID 的 `Fn::GetAtt`、`Ref` 与 Outputs 会失去目标，云端工程去留见下节。
2. **返回的标题、时间线或名称与本次目标不符**：先核对参数绑定与取值来源（`Ref`、默认值、条件）及下游引用是否指向本次更新的工程；仍不符再核对云端实际值与资源定义，不先删除重建。
3. **下游读到旧的标题或修改时间**：经 `DATASOURCE::VOD::EditingProjects` 取值时，默认 `RefreshOptions: Never` 不重查，旧值属预期，需最新值才显式 `Always`；该数据源不返回 `Timeline`、`CreateTime`、`EditingProjectName`，不能用其核对这三项，见[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)。
4. **栈操作报错**：按报错信息对照官方资源页与 `GetResourceType` schema；摘录未覆盖具体云端错误原因，不猜测，也不以删除重建代替排查。

时间线 JSON 结构校验与素材上传/转码等前置依赖，摘录未覆盖，不在本页推断；核对入口为[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)与[点播产品文档](https://help.aliyun.com/zh/vod/)，必要时先在测试栈验证。

## 删除/替换与素材链路的证据边界

- 官方资源页只给出属性、更新标记与返回值，未说明删除资源、替换逻辑 ID 或强制替换时云端工程是否删除、保留、解除管理或可恢复，也未说明时间线与素材受何影响、保护属性是否覆盖。不把存储侧「解除关联不删 Bucket/文件」或替换语义外推到工程；生产栈操作前先核验资源定义、`GetResourceType` 与云端实际行为，可先在测试栈验证。
- 操作前盘点 `Fn::GetAtt`、`Ref`、`DependsOn`、`Condition` 与 Outputs 中的引用；离线校验、预览或栈执行成功不证明云端工程保留或业务可用。
- 需要保留旧工程时：先用可原地更新的字段保持原资源不变；确需移除或替换，先记录必要的时间线与工程标识并云端核对，必要时把旧工程留在原管理方、先切换下游引用再操作。

## 字段与示例的边界

1. 字段类型、必填性、允许更新与返回属性以[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)为准；本页未覆盖的字段或出现冲突时，再查官方资源页或 `GetResourceType` schema。不要从 `DATASOURCE::VOD::Storage`、`ALIYUN::VOD::Storage` 或其他产品资源的返回清单补位。
2. 得出「类型不存在、字段不存在、输出不可用」前，先确认查的是创建/更新资源本身；需要只读查询时另找对应数据源或官方 API，不用本资源的创建返回属性当查询能力。
3. 摘录或页面示例只覆盖部分内容时，称为常见示例并链接完整定义；不把示例写成完整枚举或校验白名单。

## 容易踩的坑

- **必填与可选混淆**：`Title` 必填；`EditingProjectName` 与 `Timeline` 可选，不追加未要求的默认值、示例时间线或元数据。
- **给必填参数加未要求的 `Required: true`**：必填由无 `Default` 表达，`Required` 不参与验证；调用方未要求的参数元数据不追加。
- **把可更新变更误判为替换**：先改属性，不删旧工程、换逻辑 ID 或套用存储替换流程。
- **`Timeline` 类型错误**：属性类型为 String，内容须为 JSON 格式字符串；传对象或非 JSON 字符串都会引入配置错误。
- **把标题当工程标识**：下游引用 `EditingProjectId`；`Title` / `EditingProjectName` 会随配置更新而变化。
- **字段语义串线**：不把存储标识、存储地址或数据源刷新属性填入工程资源；多个标题类参数并存时先核对调用方绑定，也不要把工程标题参数误绑到存储输入。
- **混用返回属性**：存储数据源输出与工程 `Fn::GetAtt` 属性集不同，不互相补位。
- **假设删除/替换的云端结果**：官方摘录未说明该动作，生产操作前必须核验。
- **条件不一致**：工程资源与引用它的输出未挂同一条件时，条件关闭会留下悬空引用；仅业务确需按条件取舍时才引入条件。
