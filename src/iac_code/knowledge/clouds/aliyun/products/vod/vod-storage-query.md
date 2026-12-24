# 查询已有 VOD 存储（DATASOURCE::VOD::Storage）

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。

## 何时采用

- 尚未确定业务是否需要点播时，先按[视频点播存储选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)判断；调用方已明确使用 VOD 存储时直接看本页，本页只处理已选择 VOD 后的存储查询。
- 存储已由控制台、其他栈或调用方创建/接入，模板只需读取它的信息用于 `Outputs` 或下游资源属性。
- 各环境传入不同存储标识、模板本身不创建存储的只读编排：标识由调用方以参数提供，数据源按标识查询。
- 不适合：要把新的 OSS Bucket 纳入点播（用 `ALIYUN::VOD::Storage`，见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)），或要修改存储配置（数据源只读）。仅接入而不查询时，接入资源自身的返回属性已含 `GroupId` 等，多数输出场景无需再加数据源。
- 查询目标所在的接入资源正在迁移或替换时，先按[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)核对旧接入关系、下游输出与保护策略；数据源只读，不能保护接入关系。

## 输入与依赖

- `StorageLocation`（String，必填，允许更新）：待查询存储的标识，官方描述为「存储 ID」，约束栏为「无」，文档未给出格式校验（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)）。取值以点播控制台「媒资管理配置 > 存储管理」页面或调用方提供的既有存储为准（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)），模板侧无法推导。不要误填 `GroupId` 等查询结果。
- 存储标识由调用方以无 `Default` 的参数显式绑定：创建栈时未传值 ROS 即报错，必填性由「不设默认值」保证。绑定 `StorageLocation` 的外部输入参数通常只需 `Type: String`；`Description`、`AllowedValues`、`NoEcho`、`AssociationProperty` 等说明、取值限制或元数据应与调用方、业务约定一致，未明确要求时不额外添加。`Required` 仅影响控制台表单的必填展示，不参与参数验证，不能替代无默认值（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 同名字段在 `ALIYUN::VOD::Storage` 侧是待接入的存储地址（输入），语义不同，不可混用；存储资源返回的 `StorageLocation` 可作为本数据源的查询输入。
- 查询外部已有存储：由调用方保证存储已在云端存在且属于当前账号与地域，否则部署阶段查询失败，离线 validate 无法发现。
- 查询同栈新建的 `ALIYUN::VOD::Storage`：用 `Fn::GetAtt` 取其 `StorageLocation` 返回属性，既传值又形成隐式依赖，保证创建完成后再查询，无需额外 `DependsOn`；查询值不含对该资源的引用（如直接 `Ref` 参数或字面量）时，须显式 `DependsOn` 该存储资源。

最短局部片段（占位名替换为实际名称）：

```json
"StorageLocation": { "Ref": "<存储标识参数名>" }
```

同栈先接入再查询时：

```json
"StorageLocation": { "Fn::GetAtt": ["<存储资源逻辑ID>", "StorageLocation"] }
```

## 栈更新时的刷新策略

`RefreshOptions`（String，可选，允许更新）决定栈更新时是否重新查询。有效值与默认值已按[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)核对：

- `Never`（默认值）：栈更新时从不刷新数据源。不写该属性即为此行为——栈更新后 `StorageUsage`、`StorageAcl`、`DefaultUpload` 等输出保持上次查询结果，即使云端存储状态已变化。
- `Always`：栈更新时始终重新查询，输出反映最新存储状态。

决策条件：更新已部署栈且下游 `Outputs` 或其他资源属性依赖最新存储状态（使用率、ACL、是否默认上传等）时，必须显式设 `"RefreshOptions": "Always"`；一次性交付/首次创建、接受既有快照、或希望避免每次更新都发起额外查询时，保留默认 `Never`（可不写该属性）。

迁移期尤其注意（指更新已存在的栈）：默认 `Never` 下输出停在上次查询的快照，不会反映旧接入是否已解除；要让栈更新重新查询、暴露「目标存储不存在」这类部署期失败，需显式设 `Always`，只改 `StorageLocation` 而保留 `Never` 不会重查。首次创建栈不受此限：创建时数据源总会执行查询，`RefreshOptions` 只决定栈更新时是否重查，不决定首查是否发生。接入侧的保留/删除决策见[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。

**「栈更新后查询值未变化」是刷新策略所致的预期行为，不是查询故障**：默认 `Never` 下数据源不重新查询，输出保持旧值属正常。排查顺序：先核对 `RefreshOptions`（未设置或为 `Never` 即不刷新）→ 需要最新值则改为 `Always` 后再次更新栈 → 若查询本身在部署阶段报错，再按下文区分存储不存在、账号地域不符、依赖顺序等失败原因。

## 能取到什么（Fn::GetAtt）

[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)列出的返回属性：

- `GroupId`：分组 ID；`StorageUsage`：存储使用率；`StorageAcl`：存储的 ACL 权限；`Type`：存储类别。
- `DefaultUpload`：是否默认上传；`ResourceGroupId`：资源组 ID；`StorageLocation`：存储地址。
- `CreateTime` / `GmtModified`：创建 / 修改时间。

`ALIYUN::VOD::Storage` 的可用返回属性与上面相同（[其资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)），但 `Fn::GetAtt` 须分别指向对应的已声明资源，不得混用存储资源与数据源。文档未给出这些输出的类型，需要参与拼接或计算时先确认，不要假设。输出分组 ID 的最短片段：

```json
"Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "GroupId"] }
```

## 需要列举多个存储时（DATASOURCE::VOD::Storages）

只读取单个已接入存储用上面的 `DATASOURCE::VOD::Storage`；要一次列举多个存储（迁移期核对新旧接入是否并存、默认上传归属，或按资源组筛选）改用 `DATASOURCE::VOD::Storages`（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storages)）：无必填输入，可选 `ResourceGroupId`（按资源组过滤）与 `RefreshOptions`（栈更新刷新策略，取值与语义同单存储数据源，见上文）；`Fn::GetAtt` 返回 `Storages`（存储详情列表）与 `StorageLocations`（存储地址列表），列表项官方列出 `StorageLocation`、`Type`、`DefaultUpload`、`GroupId`、`ResourceGroupId`、`StorageUsage`、`CreateTime`、`GmtModified`，未列 `StorageAcl`——需要 ACL 时用单存储数据源按标识查询。列表核对属只读，不能保护接入关系；迁移的保护与核验决策见[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。

## 条件查询

按环境选择性查询时，数据源资源与引用它的输出要挂同一 `Condition`，避免输出引用未创建的资源；仅在业务需要按条件取舍时引入，不主动添加。条件与函数的一般写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- 把 `GroupId`、`StorageUsage` 等返回属性当成查询输入，或把 `StorageLocation` 误绑到其他用途的参数：数据源的查询目标输入只有 `StorageLocation`（String），刷新策略另用 `RefreshOptions`；逐项核对 `Ref` / `Fn::GetAtt` 指向的是调用方提供的存储标识参数或同栈存储资源的 `StorageLocation` 返回属性，勿误绑开关类等其他业务参数。
- 给绑定参数追加未要求的 `Description`、`Required`、`AllowedValues`、`NoEcho`、`AssociationProperty` 等元数据：这些字段不会让无默认值参数更“必填”，也不是装饰性说明；按调用约定保持字段集最小，确有取值、脱敏或表单关联需求时才添加。
- 照搬接入资源的属性：数据源没有 `StorageType`、`DefaultUpload` 输入属性。
- 把「栈更新后输出值未变」当成查询故障：默认 `Never` 不刷新属预期，先核对 `RefreshOptions`（见上文刷新策略），再按下条排查部署期查询失败。
- 标识错误、存储不存在或不在当前账号与地域：失败发生在部署阶段，离线 validate 通过不代表云端查询成功。排查顺序：核对标识来源（控制台存储管理页）→ 核对账号与地域 → 同栈场景核对创建与查询的依赖顺序。
- 修改 `StorageLocation` 等于更换查询目标（该属性允许更新，属原地更新，不触发接入侧的替换）。是否补写 `RefreshOptions` 按上文刷新策略的决策条件判断，不是切换目标就自动必填：一次性交付/首次创建，或调用方要求保留其余所有字段和值且未提出刷新诉求时，保留默认 `Never`、不主动补写这个可选属性，以免新增未要求的字段；只有更新已有栈且要让输出反映新存储最新状态时才显式设 `Always`（默认 `Never` 下栈更新输出仍是旧存储的快照）。接入侧地址/类型变更的迁移决策见[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
