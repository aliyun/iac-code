# 文件系统列表查询与挂载准备

返回产品入口：[文件存储 NAS](knowledge://clouds/aliyun/products/nas/nas.md)。本页适用于 `DATASOURCE::NAS::FileSystems` 的只读列表查询，解决“不知道具体文件系统 ID，需按类型盘点既有对象并准备创建挂载点”的选型与排查；输入、返回与状态门槛依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)。已知单个文件系统 ID 时的配置核实见[既有文件系统的配置核实与刷新策略](knowledge://clouds/aliyun/products/nas/filesystem-config-check.md)。

## 何时采用列表查询

- 目标文件系统已由控制台、其他栈或历史部署创建，本栈不知道或不信任具体 ID，需要先按类型盘点既有文件系统，再从返回结果中选择要复用的对象，并准备 `ALIYUN::NAS::MountTarget` 等后续操作。
- 查询对象按已知信息选择：不知道 ID 时用本类型，可用 `FileSystemType` 缩小范围；已知单个 ID 且只需协议、存储、加密、付费等当前配置时，用 `DATASOURCE::NAS::FileSystem` 单查更直接；已知 ID 但要核对 `Status` 或需要列表形输出时，仍用本类型并把 `FileSystemId` 作为过滤条件。两者的返回属性清单不同，选择前先按官方定义核对目标属性是否在对应类型中。
- 只需把已知 ID 传给下游时直接绑定该参数；文件系统在同一个模板中创建时，直接用 `Fn::GetAtt` 读取创建资源返回的 `FileSystemId`，不要为取得刚创建对象的 ID 再声明列表查询。
- 本类型是只读数据源：不创建、不修改、不删除文件系统，也不接管其生命周期。不要把 `ALIYUN::NAS::FileSystem` 当作核实既有对象的手段——它是创建资源，会新建文件系统；创建输入与查询返回不能互换。
- 查询成功不等于客户端可挂载。准备挂载仍须按入口页核对网络可达、协议客户端与权限规则；本查询也不会改变或修复文件系统状态。

## 输入过滤与刷新决策

- `FileSystemType` 可选且允许更新：用于按类型筛选，官方取值为 `all`（默认，返回所有类型）、`standard`、`extreme`、`cpfs`。不传默认查全部，不是只查通用型；后续资源只接受某一类型的存储、协议或挂载语义时，先用该输入缩小范围，再按返回字段核对，不要假设列表里都是同一类型。
- `FileSystemId` 可选且允许更新：知道目标 ID 时用于限定查询对象；不知道 ID 时不必填写，也不应把控制开关、挂载点域名、权限组名等其他资源的输入填到这里。改这个值是更换查询对象，不是给文件系统改名，也不会修改既有对象。
- `RefreshOptions` 可选且允许更新：取 `Always` 或 `Never`，默认 `Never`，资源栈更新时默认不重新查询，列表、状态与详情停留在首次读取结果。用状态决定是否创建挂载点、或盘点依赖最新事实时，显式设置 `Always`；只需首次盘点快照时可保留默认。
- 该数据源输入为 `FileSystemType`、`FileSystemId` 与 `RefreshOptions`。不要把创建资源的输入（如 `ProtocolType`、`StorageType`、`Capacity`、`Bandwidth`）当作查询过滤条件；这些是创建语义或返回详情中的事实。把过滤条件外置为模板参数时，参数是否必填由调用方是否必须提供决定，不因资源属性可选而自动补默认值。
- 出现输入参数报错时，逐项核对调用方明确绑定的参数名、参数类型与 `Ref` 目标，确认传入值确实是文件系统 ID 或类型，而不是误用了另一资源的输入；修正后再核对下游引用。

## 返回结构与状态门槛

- 顶层返回属性为 `FileSystemIds` 与 `FileSystems`：前者是文件系统 ID 列表，适合盘点与下游选择；后者是详情列表，适合读取 `Status`、`StorageType`、`Capacity`、`ChargeType`、`Bandwidth`、`MeteredSize`、`MeteredIASize` 等详情字段。仅拿到 ID 列表不能证明对象处于 `Running`；`MeteredSize` 反映上一小时最大使用量，`MeteredIASize` 是低频介质存储用量，两者不能互相替代，也不能当作实时用量。完整返回字段以官方资源定义为准。
- `Status` 等详情字段在 `FileSystems` 列表内部，不能作为数据源顶层的 `Fn::GetAtt` 属性；输出用 `Fn::GetAtt` 逐字引用官方属性名，不要用 `Ref` 引用数据源自身，也不要用输入参数回显代替查询结果。
- 与 `DATASOURCE::NAS::FileSystem` 单查区分：单查返回单个对象的配置清单，本类型返回两个列表；单查的官方返回清单不含 `Status`，挂载前状态门槛应读本列表查询的详情列表。类型或输出报错时，分别核对创建与只读查询各自支持的返回属性，不能混用单复数或清单外名称。
- 仅 `FileSystems` 详情中的 `Status` 为 `Running`（运行中）时才可以继续创建挂载点等后续操作；`Pending`（正在处理任务）、`Stopped`（不可用）、`Extending`（扩容中）、`Stopping`（停机中）、`Deleting`（删除中）均不能当作可挂载对象，先暂停后续创建动作，按状态对应的产品处理路径处置。计划创建挂载点前，先核对状态，再核对网络类型、交换机与权限组。

## 常见故障与排查顺序

1. 类型未解析或选错：确认使用的是只读列表类型 `DATASOURCE::NAS::FileSystems`，不是创建类型 `ALIYUN::NAS::FileSystem`，也不是按 ID 单查的 `DATASOURCE::NAS::FileSystem`。
2. 输入报错：核对输入的命名与绑定；`FileSystemId` 必须绑定文件系统 ID，`FileSystemType` 必须是官方类型取值，而不是控制开关、环境参数或其他资源输入；逐个核对调用方明确指定的绑定与下游引用。
3. 输出报错：顶层输出只引用 `FileSystemIds` 或 `FileSystems`；`Status` 等详情字段从 `FileSystems` 列表读取，不要混用单查的单对象属性名。
4. 挂载准备失败或误判：读取 `FileSystems` 中的 `Status`，非 `Running` 先暂停创建挂载点等后续操作并处置状态，不要把不可用、扩容中、停机中或删除中的对象当作可挂载对象。
5. 结果过期：确认是否需要把 `RefreshOptions` 设为 `Always`，更新后再依据刷新后的列表选择对象并复核状态；不要用创建动作“核实”既有对象，也不要把旧列表当成当前事实。

## 官方资料

- `DATASOURCE::NAS::FileSystems`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems
- `DATASOURCE::NAS::FileSystem`（单查对照）：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem
- `ALIYUN::NAS::FileSystem`（创建语义对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `ALIYUN::NAS::MountTarget`（后续挂载操作对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
