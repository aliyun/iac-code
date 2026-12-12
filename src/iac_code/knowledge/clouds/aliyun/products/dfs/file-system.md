# 规划 DFS 文件系统

[返回文件存储HDFS产品入口](knowledge://clouds/aliyun/products/dfs/dfs.md)。

`ALIYUN::DFS::FileSystem` 用于创建 HDFS 文件系统。创建前先确定可用区、容量、存储介质、冗余与吞吐模式；这些选择决定必填属性、条件依赖和后续调整空间。以下属性均位于 `Properties` 下，字段依据[官方 FileSystem 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82)。

## 创建前的基础选型

- `ZoneId` 必填，用于指定可用区。宜通过参数传入，并在部署前结合目标地域的可用性与库存确定，不写死某个公共示例可用区。
- `ProtocolType` 必填，已核实取值为 `HDFS`。
- `SpaceCapacity` 必填，为 integer，单位 GiB，范围 1~10485760；实际数据量达到容量后无法继续写入，因此容量选择会影响写入可用性。
- `StorageType` 必填，可选 `STANDARD`（标准型，默认语义）或 `PERFORMANCE`（性能型）。虽然 `STANDARD` 有默认值说明，ROS 必填属性仍应显式提供。

字符串属性可引用 `String` 参数，`SpaceCapacity` 应引用 `Number` 参数；参数化不会绕过最终的类型、枚举和范围校验。

## 冗余与吞吐选择

- `DataRedundancyType` 可选：`LRS` 为本地冗余（默认语义），`ZRS` 为同城冗余。现有摘要中 ZRS 的附加适用条件被截断，选用前必须查官方完整定义，不把取值存在等同于所有地域、可用区或库存均支持。
- `ThroughputMode` 可选：`Standard` 为标准吞吐（默认语义），`Provisioned` 为预置吞吐。枚举首字母大写，不能与全大写的存储类型混写。
- 选择 `Provisioned` 时，`ProvisionedThroughputInMiBps` 变为条件必填；其为 integer，单位 MB/s，范围 1~5120。未选择预置吞吐时，不主动补写该可选能力。

## 名称、预留字段与输出

- `Description` 可选，已核实长度上限 100。
- `FileSystemName` 可选，现有摘要载明长度 6~64、须全局唯一且不能为空，但完整命名规则被截断；涉及字符集或更细校验时以官方 schema 为准。
- `PartitionNumber` 是预留参数，不用于实现业务能力；`StorageSetName` 也是预留参数，已核实长度上限 100。不要用它们承载业务命名、分区或扩缩容逻辑。
- 创建成功后，`Fn::GetAtt` 可获取 `FileSystemId`。该 ID 用于文件系统自身的输出引用，不能替代访问规则所需的权限组 `AccessGroupId`；权限配置见[配置 DFS 权限组与访问规则](knowledge://clouds/aliyun/products/dfs/access-group.md)。

## 易错边界

- `HDFS`、`STANDARD`/`PERFORMANCE`、`LRS`/`ZRS`、`Standard`/`Provisioned` 的大小写各不相同，必须逐字段保留。
- `SpaceCapacity` 的 GiB 与 `ProvisionedThroughputInMiBps` 的 MB/s 不是同一单位，两个属性都应写数值而不是带单位的字符串。
- 摘要未完整覆盖的 ZRS 适用条件和命名细则应通过官方文档或 `GetResourceType` 查询。完整属性与示例见[官方 FileSystem 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82)；离线模板解析不能验证地域能力、库存、配额或部署结果。
