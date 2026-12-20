# 查询已有云剪辑工程（DATASOURCE::VOD::EditingProjects）

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。本页只处理已有云剪辑工程的批量只读查询与排查；由本栈创建、更新工程见[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)，存储查询见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 何时采用

- 云剪辑工程已由控制台、其他栈或调用方创建，本栈只需批量读取工程标识与状态等基础信息，供 `Outputs` 或下游资源使用，不接管工程生命周期：用只读的 `DATASOURCE::VOD::EditingProjects`。它不创建、不修改工程，不要为「补齐资源」改用 `ALIYUN::VOD::EditingProject`（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)）。
- 不需要先拿到工程 ID 才能查询：官方属性表无必填输入，`Title` 只是可选过滤项；工程 ID 是返回值，不是输入。
- 工程由本栈 `ALIYUN::VOD::EditingProject` 创建，下游只需标识、标题、名称、时间线、创建/修改时间：直接 `Fn::GetAtt` 引用该资源的返回属性，既取值又形成同栈依赖（返回属性清单见[配置迁移专题](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)）；为同栈刚创建的工程再加只读查询只增加刷新与排查面。
- 下游需要工程 `Status`：官方只在数据源 `EditingProjects` 详情列表项中列出 `Status`，`ALIYUN::VOD::EditingProject` 的返回属性清单未列它；需要状态时按本页查询。
- 不适用：要创建或更新工程、要读取存储信息；本数据源没有存储类输入，工程创建资源的属性也不能当作查询输入。

## 输入、过滤与绑定核对

[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)与 `GetResourceType` schema 摘要给出的输入属性均无必填项，且允许更新：

- `Title`（String）：云剪辑工程标题过滤项，不是工程 ID。承接调用方输入时，按调用方明确指定的标题参数用 `Ref` 绑定，参数 `Type` 按属性类型填 `String`；不写该属性即不带标题过滤，不要为「补齐配置」添加。官方未说明匹配方式（精确/模糊）与唯一性约束，不作断言；返回值为列表，按可能匹配多个工程规划，不假设标题唯一。
- `RefreshOptions`（String）：栈更新时数据源的刷新策略，有效值 `Never`（默认值，不写该属性即默认，更新堆栈时不刷新）与 `Always`（更新时始终刷新），取值与语义同存储数据源（[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）。
- 本数据源没有工程 ID、状态、地域等输入属性；官方示例仅用 `Title` 过滤属常见示例，完整输入定义见官方资源页。

绑定排查（模板存在多个参数时逐项核对）：`Title` 只应绑定标题类参数。把交付/环境开关等其他业务参数误绑到 `Title`，会把开关取值当标题过滤，查询结果与预期不符；标题参数同样不要误绑到其他资源的输入。核对调用方明确指定的参数名、`Ref` 目标与下游引用，不因名称相似混用；参数元数据按调用约定保持最小。

最短局部片段（占位名替换为实际名称）：

```json
"Title": { "Ref": "<云剪辑工程标题参数名>" }
```

## 返回值与字段层级

`Fn::GetAtt` 顶层返回属性只有两个（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)）：

- `EditingProjectIds`：在线编辑项目的 ID 列表。只需要工程标识集合时用它。
- `EditingProjects`：在线编辑项目的详情列表。需要逐工程信息时用它。

`Status`（工程状态）、`ModifiedTime`（上次修改时间）、`RegionId`（工程地域 ID）、`Title`（工程标题）与 `EditingProjectId` 是 `EditingProjects` 详情列表的条目字段：不在 `EditingProjectIds` 层，也不是顶层 `Fn::GetAtt` 属性。下游要状态或修改时间时，先取 `EditingProjects` 再用列表选择函数取项，不从 ID 列表拼接；函数写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

**`EditingProjectId` 的官方描述歧义**：数据源返回表把它描述为「在线编辑项目的名称」，但同页把 `EditingProjectIds` 定义为「在线编辑项目的 ID 列表」，创建资源 `ALIYUN::VOD::EditingProject` 的同名返回属性也是供下游引用的工程标识（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)）。本页按字段名与创建资源定义把 `EditingProjectId` / `EditingProjectIds` 当工程 ID/标识，不把「名称」字样理解成另一个标题字段；要作为生产上的稳定引用键时，先用一次实际查询结果或 `GetResourceType` schema 核对取值形态。

## 稳定引用键怎么选

- **工程 ID 优先**：`EditingProjectId` / `EditingProjectIds` 是稳定引用键——返回值按 ID 命名并单独提供 ID 列表，工程创建资源的下游引用也使用 `EditingProjectId`。
- **标题不作标识**：`Title` 供人工识别，是可更新的过滤与展示字段，官方约束栏为「无」且未说明唯一性；标题更新后按标题建立的对应关系会失效。
- **下游取值**：只传标识集合用 `EditingProjectIds`；需要状态、修改时间、地域或标题核对用 `EditingProjects`，再从列表项取 `EditingProjectId` 作引用键。

输出工程 ID 列表的最短片段（占位名替换为实际逻辑 ID）：

```json
"Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "EditingProjectIds"] }
```

## 刷新与查询时点

- `RefreshOptions` 的官方语义限定「资源栈更新时」：不写该属性即默认 `Never`，更新已部署栈时不重查，`Outputs` 停留在上次查询快照；官方摘录未说明首次创建时的执行时点，若首次输出就是下游判断依据，用栈事件与实际输出核对，不把 `Never` 解释成禁用查询（刷新取值与语义另见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）。
- 下游依赖最新工程状态（`Status`）或修改时间（`ModifiedTime`）时：更新已部署栈前显式 `"RefreshOptions": "Always"`，栈更新完成后用实际输出核对列表项 `Status` / `ModifiedTime` 是否达到预期时点，必要时对照控制台工程状态与修改时间；一次性交付、首次创建或接受快照时保留默认 `Never`（可不写该属性）。
- 查询本栈刚创建的工程：优先直接引用创建资源的返回属性；确需经数据源查询时，让查询输入引用该资源返回属性或显式 `DependsOn`，保证创建先于查询；标题过滤可能匹配多个工程，引用键仍取列表项 `EditingProjectId`。

## 空结果与查询失败怎么分

官方摘录未说明标题匹配方式、无匹配时的返回形态（空列表还是报错），也未覆盖分页行为、查询权限要求与可查询的地域范围（是否仅限栈所在地域）；本页对这些不作断言，核对入口是[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-editingprojects)、`GetResourceType` schema 与实际报错。不依赖未证实细节的区分口径：

1. **栈操作对数据源资源报错**：按查询失败处理。查询随栈创建/更新执行，此时报错不等于「查不到结果」；按报错信息与官方资源页核对，不要立刻新建工程。
2. **栈操作成功但输出为空或不符合预期**：属查询结果问题，不是部署失败。先核对 `Title` 过滤值的来源与拼写、是否误绑其他用途参数 → 再核对匹配方式（官方未说明，用实际值对照或查官方资料）→ 最后确认工程确实在当前账号与目标环境内。数据源只读，不会因查不到而新建工程；确需新建时显式改用 `ALIYUN::VOD::EditingProject` 并规划配置，不要重复新建造成多份工程。
3. **判定用实际输出**：无匹配时的具体形态未文档化，判断「无匹配」看实际栈输出的列表内容，不猜空列表或报错。离线 validate 只校验模板结构与属性名，不代表云端查询成功。

## 条件查询

按环境启用数据源时，数据源资源与引用它的 `Outputs` 挂同一 `Condition` 并复用已有条件，避免条件关闭时输出引用未创建的资源；仅业务确需按条件取舍时才引入。条件与函数的一般写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- **把标题当稳定标识**：标题可更新且官方未说明唯一性；稳定引用用 `EditingProjectId` / `EditingProjectIds`。
- **以为必须先拿到工程 ID 才能查询**：无必填输入，`Title` 是可选过滤，工程 ID 是输出不是输入。
- **把查不到结果当部署失败并重复新建工程**：按上文口径先核对过滤与匹配；只读场景不接管生命周期，不新建工程。
- **误绑输入**：`Title` 绑到环境开关等其他用途参数，或把 `Status` 等返回字段当输入；输入只有 `Title` 与 `RefreshOptions`。
- **参数类型填错**：`Title` 为 String，绑定参数用 `Type: String`；本数据源无对象、列表或整数输入。
- **字段层级混淆**：状态、修改时间、地域在 `EditingProjects` 列表项，不在 ID 列表，也不是顶层 `Fn::GetAtt` 属性。
- **返回属性互相补位**：创建资源返回 `CreateTime`、`Timeline`、`EditingProjectName` 等，本数据源未列；本数据源列出 `RegionId`、`Status`，创建资源未列。创建与只读查询、存储资源各自支持的输入和返回属性按自身官方定义核对，不用另一资源的输入或输出补位。
- **默认刷新误解**：默认 `Never`，栈更新不重查，输出不变属预期；需要最新状态/修改时间才显式 `Always`。
- **条件不一致**：数据源与引用它的输出条件不同，条件关闭时留下悬空引用。
- **示例当完整定义**：官方示例与摘录只覆盖部分内容时称为常见示例并链接完整定义，不把示例取值当完整枚举或校验白名单。
