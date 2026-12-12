# 按类型盘点既有 NAS 文件系统

`DATASOURCE::NAS::FileSystems` 用于盘点和筛选既有文件系统，批量取得 ID、状态、容量、计费与带宽等信息；它只读，不创建、修改或删除文件系统，也不接管其生命周期。返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。

## 何时采用

- 需要按文件系统类型筛选多个对象，或需要 `FileSystemIds`、`FileSystems` 两种列表供栈输出和后续核对时，使用本数据源。已知 ID 且只需把 ID 传给挂载点、文件集或协议服务时，直接引用调用方提供的 String 参数即可，不必增加查询。
- 已知 ID，需要 `ProtocolType`、`ZoneId`、`EncryptType` 等单对象返回属性时，使用 `DATASOURCE::NAS::FileSystem`，见[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)。本数据源即使通过 `FileSystemId` 缩小到单个对象，仍返回 ID 列表与详情列表，不替代单查的属性接口。
- 需要新建存储或由 ROS 接管生命周期时，改用 `ALIYUN::NAS::FileSystem`。查询成功不代表已经具备挂载点、网络可达性或客户端授权；挂载依赖见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 筛选与刷新决策

依据[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)，三个输入均为可选 String 且允许更新：

- `FileSystemType` 按类型筛选：`all`（默认）查询所有类型，`standard` 为通用型 NAS，`extreme` 为极速型 NAS，`cpfs` 为文件存储 CPFS。省略即查询所有类型；这里是查询筛选条件，不是创建侧规格组合。
- `FileSystemId` 按既有文件系统 ID 缩小查询范围；省略时按 `FileSystemType` 盘点。环境相关 ID 通常由无默认值 String 参数传入，局部属性可写为 `"FileSystemId": {"Ref": "ExistingFileSystemId"}`，其中参数名按模板实际声明替换。改传 ID 是改查对象，不是修改文件系统，也不改变返回值的列表形态。
- `RefreshOptions` 仅支持 `Never`（默认）与 `Always`。`Never` 在栈更新时不刷新，可能继续引用栈外增删、扩缩容或状态变化前的结果；盘点或下游判断必须反映当前 ID、状态或容量时显式选 `Always`。首次创建栈仍会查询，刷新策略本身不会修改文件系统。

ID 是否存在、是否与类型条件匹配以及实际命中数量，只能在部署查询后确认；不要把三个可选输入写成所有模板的必填项。

## 列表输出与引用

顶层返回值为 `FileSystemIds`（文件系统 ID 列表）与 `FileSystems`（文件系统详情列表），两者均为 List。通过 `Fn::GetAtt` 引用，下面是可放入输出 `Value` 的局部表达式，`ExistingFileSystems` 应替换为模板中实际声明的数据源逻辑 ID：

```json
{"Fn::GetAtt": ["ExistingFileSystems", "FileSystemIds"]}
```

```json
{"Fn::GetAtt": ["ExistingFileSystems", "FileSystems"]}
```

第一个表达式输出 ID 列表，第二个输出详情列表，不能把后者当作单个详情对象或直接当字符串使用，也不要对本数据源直接引用单查的 `FileSystemId`、`ProtocolType` 等顶层返回属性。`Status`、`StorageType` 等是 `FileSystems` 详情元素中的字段，不是额外的顶层 `Fn::GetAtt` 属性。完整的详情字段、类型、单位和官方示例见[官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems#concept-726a1e3)。

离线可核对逻辑 ID 已声明、属性名拼写及 `Fn::GetAtt` 参数顺序；实际 ID、详情、命中数量与列表顺序只能在部署查询后取得，离线检查不能证明云端存在匹配对象。数据源按条件启用时，引用其列表的输出或下游资源应采用一致条件，避免引用未创建的数据源。

## 影响后续操作的详情

- `Status`：只有 `Running` 才能进行创建挂载点等后续操作。ID 出现在列表中或查询成功都不等于目标已就绪；本数据源只报告状态，不会自动等待或修复。不要把整个 ID 列表直接传给只接受单个 `FileSystemId` 的 `ALIYUN::NAS::MountTarget`、`ALIYUN::NAS::Fileset` 或 `ALIYUN::NAS::ProtocolService`，应先选定具体对象并核对状态，再满足对应网络、类型与权限依赖。
- `StorageType`：合法取值随文件系统类型而异，不能用单一枚举校验 `all` 的混合结果，也不要与 `FileSystemType` 混为一谈。具体组合以[官方返回定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)为准，不从局部样例推断完整枚举。
- `Capacity` 的单位为 GiB，`Bandwidth` 的单位为 MB/s，可用于容量与性能盘点；`ChargeType` 可核对 `Subscription`（包年包月）、`PayAsYouGo`（按量付费）与 `Package`（已绑定存储包）。这些返回值只反映查询时的现状，不执行扩容或计费变更。

## 官方资料

- [DATASOURCE::NAS::FileSystems](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)
- [DATASOURCE::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)
- [ALIYUN::NAS::MountTarget](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget)
