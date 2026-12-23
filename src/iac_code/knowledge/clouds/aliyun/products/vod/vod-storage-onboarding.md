# 接入自有 OSS Bucket 作为点播存储（ALIYUN::VOD::Storage）

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。尚未确定是否使用点播时，先按[视频点播存储选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)判断；已确定使用点播则直接看本页，媒资已在 OSS 或需要 OSS 高级功能本身不是接入理由。本页后续「接入前提」只判断已决定使用点播时，这个 Bucket 能否成功接入，不能反过来当作选择点播的依据。

## 何时采用

- 已确定使用点播，且媒资存放在 OSS 自有 Bucket 或需要 OSS 高级功能，希望由点播统一处理与分发：把该 Bucket 添加到视频点播。添加不会移动或修改 Bucket 中的现有文件；解除关联也只解除点播与 Bucket 的关系，不删除 Bucket 或其中文件（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)）。
- 只需读取一个已接入存储的信息 → 用数据源，见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 接入前提

官方存储管理文档给出的使用限制，任一不满足都会导致接入失败或媒资不可用：

- Bucket 必须与视频点播服务在同一地域。
- 仅支持「标准存储」类型的 OSS 自有 Bucket。
- 已绑定媒体处理（MPS）服务的 Bucket 无法添加，需先解绑。
- 添加前已存在的存量媒资，需通过注册媒资信息接口注册到点播后，才能转码、截图、获取播放地址；添加后通过点播新上传的媒资无需再注册。
- 为避免点播与 OSS 两侧数据不一致导致播放或处理失败，媒体文件的增、删、改建议统一通过点播服务进行。

## 资源侧约束

- 必填 `StorageLocation`（存储地址）与 `StorageType`（存储类型），两者官方标注不允许更新：变更只能经替换更新完成（默认关闭）；替换计划删除并重建 ROS 资源，云端旧接入关系是否解除须核验。启用方式与保护决策见[迁移专题](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。该变更影响引用它的查询与输出，设计时把存储标识当作稳定输入（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)）。
- `DefaultUpload` 可选、Boolean、允许更新，表示是否为默认上传地址；应写布尔 `true` / `false`，不是字符串，只在调用方要求指定默认上传行为时写入。接入多个 Bucket 时，也可在控制台存储管理页把其中一个「设为默认」，该地域上传的媒体资源将自动存储至默认地址。允许更新的属性走原地更新，不触发替换更新。
- 返回属性与数据源同名同义，清单与语义见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)，此处不重复；同栈先接入再查询的依赖构造也在该专题。

## StorageType 取值与生效条件

`StorageType`（存储类型）必填且不可更新。当前经核实的取值只有一个：

- **`OSS`**：已确定把自有 OSS Bucket 接入点播，且模板必须直接填写具体值时使用。依据是[接入资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)说明 `ALIYUN::VOD::Storage` 用于添加 OSS 自有 Bucket，`StorageType` 为 String、必填、不允许更新且约束栏为「无」；[DescribeVodStorageData](https://help.aliyun.com/zh/vod/developer-reference/api-vod-2017-03-21-describevodstoragedata) 的 `StorageType` 参数固定取值为 `OSS`。该值对应的存储来源是 OSS 自有 Bucket，不是点播托管系统 Bucket，也不代表其他来源可用。

不要把这个单值写成完整白名单：官方接入资源页未列 `AllowedValues`，`DescribeVodStorageData` 的固定值只是同场景印证。后续来源或官方 schema 变化时，仍先查资源定义与 ROS `GetResourceType` schema，再与同来源已接入存储对照；均未给出一致结果时保持待核对，不猜。落值前先区分两个概念，避免把 OSS 存储类别误当接入类型：

- **OSS 存储类别**：标准、低频、归档等 Bucket/对象的存储层级，以及 Bucket 冗余类型；「接入前提」中的「仅支持标准存储」核对的是待接入 Bucket，属于这一类。
- **VOD `StorageType`**：点播侧描述存储来源/接入类型，用于把自有 OSS Bucket 接入点播；它不是 OSS 存储类别，也不能把「标准存储」或冗余类型直接填入。

仍需查证时的顺序（某一步已给出与本次存储来源一致、可复核的结果时可停止）：

1. 查[接入资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)与 ROS `GetResourceType` schema 的 `AllowedValues` 或属性描述。
2. 查点播控制台「媒资管理配置 > 存储管理」中同来源既有存储显示的类型（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)）。
3. 对同来源已接入存储，用 `DATASOURCE::VOD::Storage` 的 `Type` 返回属性作实际生效值对照（[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）；它可作对照证据，不是接入输入，也不是文档化白名单。

选择与生效判断：

- 填写 `OSS` 的条件是：已确定使用点播、待接入对象是自有 OSS Bucket、模板必须落值。它不是「业务应该选择点播」的理由，也不适用于只需对象存储或使用点播托管系统 Bucket 的场景。
- 同地域、标准存储、未绑定 MPS 等接入前提独立于该字段，须分别核对；`OSS` 取值正确不能替代任何前提满足。
- 来源未确认或查证未完成时，不要用示例值、其他接口的枚举、数据源只读 `Type` 或猜测值填充；模板必须先保留结构时，用无默认值的 String 参数交给调用方核实后传入。

已核实场景的最短局部片段：

```json
"StorageType": "OSS"
```

## 配置迁移与既有资源保护

变更 `StorageLocation` / `StorageType` 只能替换更新；替换计划删除并重建 ROS 资源，官方未说明云端接入关系在替换中的具体动作，也未承诺 `DeletionPolicy: Retain` 覆盖替换清理。要保留旧接入关系，保持旧资源输入不变并行迁移。保留/删除决策、保护属性与栈策略语义、下游引用与输出核对时点、Bucket 与存量媒资云端核验，见[点播存储配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。

## 接入后的权限与播放地址

- 接入的自有 Bucket 的 ACL 默认为「私有」，安全性高，访问由点播服务鉴权控制；改为「公共读」存在被盗链、非法下载产生高额流量的风险，仅在评估业务安全需求后使用（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)）。
- 经点播鉴权生成的播放地址默认有效期 3600 秒，需要更长有效期时通过 `GetPlayInfo` 接口调整。

## 容易踩的坑

- 忽略同地域、标准存储、未绑定 MPS 前提，或以为接入后存量媒资可直接播放（仍需注册媒资信息）。
- 把 OSS 存储类别（标准、低频、归档）或 Bucket 冗余类型填进 `StorageType`，或给它填示例值、其他接口的枚举与猜测值；取值查证与生效条件见上文「StorageType 取值与生效条件」。也不要把数据源的 `RefreshOptions` 写进本资源。
- 在更新场景直接修改 `StorageLocation` / `StorageType`，或未核验就把 `DeletionPolicy=Retain` 当替换保护：迁移与保护决策见[迁移专题](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
- 把「解除关联不删 Bucket/文件」当成旧接入关系、媒资注册或播放链路不受影响。
