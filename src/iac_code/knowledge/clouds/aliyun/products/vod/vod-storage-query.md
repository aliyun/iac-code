# 查询已有 VOD 存储（DATASOURCE::VOD::Storage）

## 何时采用

- 存储已由控制台、其他栈或调用方创建/接入，模板只需读取它的信息用于 `Outputs` 或下游资源属性。
- 各环境传入不同存储标识、模板本身不创建存储的只读编排：标识由调用方以参数提供，数据源按标识查询。
- 不适合：要把新的 OSS Bucket 纳入点播（用 `ALIYUN::VOD::Storage`，见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)），或要修改存储配置（数据源只读）。仅接入而不查询时，接入资源自身的返回属性已含 `GroupId` 等，多数输出场景无需再加数据源。

## 输入与依赖

- `StorageLocation`（String，必填，允许更新）：待查询存储的标识，官方描述为「存储 ID」，约束栏为「无」，文档未给出格式校验（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)）。取值以点播控制台「媒资管理配置 > 存储管理」页面或调用方提供的既有存储为准（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)），模板侧无法推导。不要误填 `GroupId` 等查询结果。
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

`RefreshOptions`（String，可选，允许更新）决定栈更新时是否重新查询。ROS 属性摘要给出的 `AllowedValues` 为 `Always`、`Never`，`Never` 表示栈更新时不刷新数据源；摘录未给出默认值与各取值的完整语义，需要确认时查[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)或 `GetResourceType`，不要把示例取值当成完整枚举或默认值。只在调用方要求控制更新行为时写入；若希望栈更新时不重新读取，显式设置刷新策略，而不是依赖未确认的默认值。

## 能取到什么（Fn::GetAtt）

返回属性及语义已按官方资源页核对：

- `GroupId`：分组 ID；`StorageUsage`：存储使用率；`StorageAcl`：存储的 ACL 权限；`Type`：存储类别。
- `DefaultUpload`：是否默认上传；`ResourceGroupId`：资源组 ID；`StorageLocation`：存储地址。
- `CreateTime` / `GmtModified`：创建 / 修改时间。

`ALIYUN::VOD::Storage` 的可用返回属性与上面相同（[其资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)），但 `Fn::GetAtt` 须分别指向对应的已声明资源，不得混用存储资源与数据源。文档未给出这些输出的类型，需要参与拼接或计算时先确认，不要假设。输出分组 ID 的最短片段：

```json
"Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "GroupId"] }
```

## 条件查询

按环境选择性查询时，数据源资源与引用它的输出要挂同一 `Condition`，避免输出引用未创建的资源；仅在业务需要按条件取舍时引入，不主动添加。条件与函数的一般写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- 把 `GroupId`、`StorageUsage` 等返回属性当成查询输入：数据源的输入只有存储标识。
- 照搬接入资源的属性：数据源没有 `StorageType`、`DefaultUpload` 输入属性。
- 标识错误、存储不存在或不在当前账号与地域：失败发生在部署阶段，离线 validate 通过不代表云端查询成功。排查顺序：核对标识来源（控制台存储管理页）→ 核对账号与地域 → 同栈场景核对创建与查询的依赖顺序。
- 修改 `StorageLocation` 等于更换查询目标（该属性允许更新）；栈更新时是否重新读取由刷新策略决定。
