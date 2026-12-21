# 查询已有云剪辑工程（DATASOURCE::VOD::EditingProjects）

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。本页只处理已有云剪辑工程的批量只读查询、查询目标迁移与排查；由本栈创建、更新工程见[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)，存储查询见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 何时采用

- 工程已由控制台、其他栈或调用方创建，本栈只批量读取标识与状态等基础信息供 `Outputs` 或下游，不接管生命周期：用只读 `DATASOURCE::VOD::EditingProjects`。它不创建、不修改工程，不要为「补齐资源」改用 `ALIYUN::VOD::EditingProject`（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)）。
- 无需先有工程 ID：官方属性表无必填输入，`Title` 只是可选过滤；工程 ID 是返回值，不是输入。
- 下游需要工程 `Status`：官方只在数据源详情项列出，创建资源返回清单未列，按本页查询。
- 不适用：创建/更新工程、读取存储；无存储类输入，工程创建资源的属性不能当查询输入。

## 输入、过滤与绑定核对

[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)与 `GetResourceType` schema 摘要给出的输入属性均无必填项，且允许更新：

- `Title`（String）：云剪辑工程标题过滤项，不是工程 ID。承接外部标题输入时，用调用方明确指定的参数 `Ref` 绑定，参数写 `Type: String` 且不设 `Default`，必填性由无默认值保证；未被要求的 `Required`、`Description`、`AllowedValues` 等元数据不追加——`Required` 只是控制台表单标记，不参与参数验证（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。不写即不带标题过滤，不为「补齐配置」添加。官方未说明匹配方式（精确/模糊）与唯一性，不作断言；返回为列表，按可能多条规划。
- `RefreshOptions`（String）：栈更新时的刷新策略，`Never`（默认，不写即默认，更新不重查）或 `Always`（更新始终重查）；取值与语义同存储数据源（[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）。
- 无工程 ID、状态、地域等输入属性；官方示例仅用 `Title` 过滤属常见示例，完整定义见官方资源页。

绑定排查（多参数时逐项核对）：`Title` 只绑标题类参数；误绑交付/环境开关会把开关取值当标题过滤。逐项核对调用方明确指定的参数名、`Ref` 目标与下游引用，不因名称相似混用其他资源的输入。

最短局部片段（占位名替换为实际名称）：

```json
"Title": { "Ref": "<云剪辑工程标题参数名>" }
```

## 只读批量查询的适用边界与下游取值分流

按[官方数据源正文](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)，可引用的返回值逐项只有：

- `EditingProjectIds`：工程 ID 列表。
- `EditingProjects`：工程详情列表；详情项为 `EditingProjectId`（工程 ID）、`Title`（标题）、`Status`（状态）、`ModifiedTime`（上次修改时间）、`RegionId`（地域 ID）。

正文未列出 `Timeline`（时间线）、`CreateTime`（创建时间）与 `EditingProjectName`（项目名称），不据此承诺可从本数据源取得，也不在下游引用。按下游所需字段分流：

- **只要标识、标题、状态、上次修改时间或地域归属**：控制台或其他栈管理的工程做盘点、把工程信息接入下游，只读查询够用。标识集合取 `EditingProjectIds`，逐工程信息取 `EditingProjects` 列表项。
- **工程由本栈 `ALIYUN::VOD::EditingProject` 创建维护**：直接 `Fn::GetAtt` 引用该工程自身返回属性（含 `Timeline`、`CreateTime`、`EditingProjectName`，完整清单见[配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)），既取值又形成同栈依赖，不叠加只读查询徒增刷新与排查面。
- **外部管理的工程需要时间线、创建时间或项目名称**：先标注现有摘录未覆盖，按[点播产品文档](https://help.aliyun.com/zh/vod/)、官方数据源页与 `GetResourceType` schema 核对后再定方案；不新建工程接管既有工程生命周期，也不推断其他获取途径。

`Title` 过滤不保证唯一，返回按可能多条规划，引用键取列表项 `EditingProjectId`，不取标题或固定下标。

**字段层级**：详情字段不在 `EditingProjectIds` 层，也不是顶层 `Fn::GetAtt` 属性；要状态或修改时间先取 `EditingProjects` 再用列表选择函数取项，不从 ID 列表拼接（函数写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

**`EditingProjectId` 的官方描述歧义**：数据源返回表把它写成「在线编辑项目的名称」，但同页 `EditingProjectIds` 是「ID 列表」，创建资源 `ALIYUN::VOD::EditingProject` 的同名返回属性也是工程标识（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)）。本页按字段名与创建资源定义当工程 ID 用，不当另一个标题字段；作生产稳定引用键前，用实际查询结果或 `GetResourceType` schema 核对取值形态。

## 稳定引用键怎么选

`Title` 官方约束栏为「无」、可更新且未说明唯一性（见上节），标题更新后按标题建立的对应关系失效；稳定引用键用 `EditingProjectId` / `EditingProjectIds`，创建资源的下游引用同样用 `EditingProjectId`。ID 是否跨删除/重建保持不变，摘录未说明，迁移前仍须核对。输出工程 ID 列表的最短片段（占位名替换为实际逻辑 ID）：

```json
"Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "EditingProjectIds"] }
```

## 刷新与查询时点

- `RefreshOptions` 的官方语义限定「资源栈更新时」：默认 `Never` 时更新已部署栈不重查，`Outputs` 停在上次查询快照；摘录未说明首次创建的执行时点，若首次输出即下游判断依据，用栈事件与实际输出核对，不把 `Never` 当禁用查询。
- 下游依赖最新工程状态（`Status`）或修改时间（`ModifiedTime`）时：更新已部署栈前显式 `"RefreshOptions": "Always"`，更新后用实际输出核对列表项 `Status` / `ModifiedTime` 是否达到预期时点，必要时对照控制台；一次性交付、首次创建或接受快照时保留默认 `Never`（可不写该属性）。
- 确需经数据源查询本栈刚创建的工程时，让查询输入引用该资源返回属性或显式 `DependsOn`，保证创建先于查询；标题过滤可能匹配多个工程，引用键仍取列表项 `EditingProjectId`。

## 查询目标迁移与既有工程保护

工程由控制台或其他栈管理、本栈把 `Title` 过滤从旧目标切到新目标时：

- **定性**：改查询条件，不是改工程配置；工程本体仍由原管理方维护，不改用 `ALIYUN::VOD::EditingProject`，也不为切换查询新建/删除工程。确需改标题、名称或时间线才走[配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)。
- **原地更新**：`Title` 与 `RefreshOptions` 官方均标注允许更新，保留数据源逻辑 ID 只改属性值，不新建第二个数据源、不删旧建新；改前盘点指向该逻辑 ID 的 `Ref` / `Fn::GetAtt` / `Condition` 与 Outputs，改后用更改集或预览确认是修改而非替换。`Title` 由参数 `Ref` 绑定时，先核对本次更新生效的取值确实指向新目标。
- **Never/Always**：下游必须随本次栈更新读到新目标才显式 `"RefreshOptions": "Always"`；否则默认 `Never` 不重查，两个返回列表仍是旧目标快照，不能声称输出已切换；下游把旧快照当新目标消费是迁移期主要风险。
- **旧结果风险**：排查下游硬编码旧工程 ID（字面量、参数默认值、映射表）、缓存旧输出与按顺序/固定下标/项数取项的引用；官方未说明排序、分页与标题唯一性，不假设「第 N 项」仍对应原工程，改按列表项 `EditingProjectId` 匹配，`Always` 更新后用实际输出核对新旧 ID 与条数。
- **查询/工程本体边界**：只读查询不接管生命周期，`RefreshOptions` 只控制是否重查，不是保留或删除保护；移除查询或整栈后云端工程的动作摘录未说明，不承诺保留或删除。保留旧工程时让工程留在原管理方，先切换下游旧 ID/顺序引用再移除查询；移除后的云端动作另行核验。工程本体删除/替换保护见[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)。

## 空结果与查询失败怎么分

官方摘录未说明标题匹配方式、无匹配时的返回形态（空列表还是报错），也未覆盖分页行为、查询权限要求与可查询的地域范围（是否仅限栈所在地域）；均不作断言，核对入口：[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)、`GetResourceType` schema 与实际报错。不依赖未证实细节的区分口径：

1. **栈操作对数据源资源报错**：按查询失败处理。查询随栈创建/更新执行，此时报错不等于「查不到结果」；按报错信息与官方资源页核对，不要立刻新建工程。
2. **栈操作成功但输出为空或不符合预期**：属查询结果问题，不是部署失败。先核对 `Title` 过滤值来源与拼写、是否误绑其他用途参数 → 再核对匹配方式（官方未说明，用实际值对照或查官方资料）→ 最后确认工程在当前账号与目标环境内。数据源只读，查不到不会新建工程；确需新建才显式改用 `ALIYUN::VOD::EditingProject` 并规划配置，避免重复新建多份工程。
3. **判定用实际输出**：无匹配形态未文档化，看实际栈输出的列表内容判断，不猜空列表或报错。离线 validate 只校验模板结构与属性名，不代表云端查询成功。

## 条件查询

按环境启用数据源时，数据源与引用它的 `Outputs` 挂同一 `Condition` 并复用已有条件，避免条件关闭时输出悬空；仅业务确需时才引入。写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- **把标题当稳定标识**：稳定引用键用 `EditingProjectId` / `EditingProjectIds`，不取标题或固定下标。
- **查不到结果当部署失败、为补字段新建工程**：只读场景不新建工程；先按「空结果与查询失败怎么分」核对过滤与匹配，缺 `Timeline`/`CreateTime`/`EditingProjectName` 时按分流小节核验官方资料与 schema。
- **误绑输入/类型**：`Title` 只绑标题类参数（`Type: String`），开关参数不绑 `Title`，`Status` 等返回字段不作输入。
- **字段层级与跨资源补位**：状态、修改时间、地域在 `EditingProjects` 列表项，不是顶层 `Fn::GetAtt` 属性；创建、只读查询与存储资源的输入与返回集不互相补位。
- **刷新与旧引用**：默认 `Never` 不重查，输出不变属预期；需最新值或随本次更新切新目标才设 `Always`，硬编码旧 ID、缓存输出、固定下标不会跟随新目标。
- **条件不一致**：数据源与引用它的输出挂同一条件，否则条件关闭时输出悬空。
- **示例当完整定义**：摘录与示例属常见示例，完整定义查官方资源页，不当完整枚举或校验白名单。
