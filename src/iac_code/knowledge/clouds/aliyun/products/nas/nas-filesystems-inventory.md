# NAS 存量文件系统盘点（迁移前批量查询与复用决策）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `DATASOURCE::NAS::FileSystems` 的存量迁移批量盘点用法：把控制台创建的多个既有文件系统纳入 ROS 统一编排前，按类型核对状态、计费与存储类型，决定哪些引用复用、哪些确需新建，并明确只读查询对既有资源的保护边界。新建文件系统的字段约束见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 何时采用

- 迁移盘点：多个控制台创建的存量文件系统纳入 ROS 前，批量读取现状（状态、计费、存储类型、容量、带宽等），区分“引用复用”与“确需新建”，避免凭记忆逐个核对。
- 只读核实：只需要读取既有文件系统的信息用于展示、选型或迁移决策，不创建、不修改、不删除任何文件系统，也不接管其生命周期。
- 盘点结论为确需新建时属于创建操作：改用 `ALIYUN::NAS::FileSystem`，链路与字段见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)，不要用本查询资源承担创建。

依赖条件：目标地域、账号权限与查询时刻的云端实际状态；按 ID 过滤时 ID 须准确。查不到或列表为空时，先核对过滤条件、地域与账号权限，修正输入后再重试；相同输入的反复查询不能替代核对。

## 查询输入与刷新策略

以下属性均位于 `DATASOURCE::NAS::FileSystems` 的 `Properties` 下，全部可选 String、允许更新，完整定义见 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)：

- `FileSystemType`：按文件系统类型过滤。官方文档列出 `all`（默认，所有类型）、`standard`（通用型 NAS）、`extreme`（极速型 NAS）、`cpfs`（文件存储 CPFS），但 ROS 资源 schema（GetResourceType）摘要中该属性的 `AllowedValues` 只有 `standard`、`extreme`、`cpfs`，不含 `all`，默认值描述也与文档页不一致。批量盘点时显式指定目标类型、按类型分别查询，不依赖默认值，也不要显式写 `all`，以免 schema 校验失败；完整定义以官方资源定义与 schema 为准。
- `FileSystemId`：按文件系统 ID 过滤，用于精确定位单个存量对象；它是查询条件而非创建命名，栈外对象用无默认值的 String 参数经 `Ref` 传入。
- `RefreshOptions`：资源栈更新时数据源的刷新策略，取值 `Never`（默认，更新栈时从不刷新，沿用先前结果）、`Always`（更新栈时始终重新读取）。

刷新策略是迁移期间最易踩的坑：默认 `Never` 下，盘点后栈外文件系统状态或计费变化，更新栈仍读到旧结果，可能据过期状态、计费做出错误的复用或切换决策。迁移期间核对最新现状须显式写 `RefreshOptions: Always`；怀疑结果陈旧先查刷新策略与栈更新时机，而不是重复查询；无需重读时保持默认。

本数据源 `Properties` 只有上述三个字段；不要把创建侧字段（如 `ProtocolType`、`StorageType`、`ChargeType`、`Capacity`）搬进查询资源，它们是 `ALIYUN::NAS::FileSystem` 的输入，不是查询过滤条件。

## 盘点结果与复用/新建决策

`Fn::GetAtt` 支持 `FileSystemIds`（文件系统 ID 列表）与 `FileSystems`（文件系统详情列表）。详情中影响决策的字段（以官方定义为准）：

- `Status`：文件系统状态。`Running`（运行中）时才可以进行后续操作（例如创建挂载点等）；`Pending`（正在处理任务）、`Stopped`（不可用）、`Extending`（扩容中）、`Stopping`（停机中）、`Deleting`（删除中）都不是可操作状态。非 `Running` 的对象应先等待状态恢复或排查原因，不要直接为其编排挂载点或安排业务切换。
- `ChargeType`：计费类型，`Subscription`（包年包月）、`PayAsYouGo`（按量付费）、`Package`（已绑定存储包）。用于识别计费形态，评估复用成本与到期风险；对同一业务重复新建只会多出一份计费。
- `StorageType`：存储类型，随文件系统类型不同，常见示例：`standard` 下为 `Capacity`（容量型）/`Performance`（性能型），`extreme` 下为 `standard`（标准型）/`advance`（高级型），`cpfs` 下为 `advance_100`/`advance_200`（100/200 MB/s/TiB 基线）。用于确认性能档与业务负载匹配，不要把通用型组合沿用到极速型或 CPFS；完整取值以官方定义为准，不要把示例当校验白名单。
- `Capacity`（容量，GiB）、`Bandwidth`（带宽，MB/s，适用条件以官方定义为准）、`MeteredSize`（使用量，上一小时最大值，Byte）、`MeteredIASize`（低频介质用量，Byte）、`CreateTime`、`Description`、`Tags`：辅助确认对象身份、规模与用途；使用量是统计值而非实时值。容量、带宽与用量单位不同，评估余量时先统一单位再比较。

决策规则：

- 复用：已承载业务数据的存量文件系统（无论包年包月还是按量付费）应以引用方式复用——用无默认值的 String 参数经 `Ref` 传入其 ID，供下游挂载点、文件集等资源引用；需要核实现状时用本数据源只读查询。不要把它声明为 `ALIYUN::NAS::FileSystem`：误声明为新建资源只会得到一个空的新文件系统，业务指向错误数据、读不到原有数据，且创建类型会接管该新资源的生命周期，而原文件系统仍在原处计费。这不是接管而是新建了错误对象：发现误声明应改回引用复用，而不是继续在新盘上初始化业务。
- 新建：仅当盘点确认没有可复用对象，或业务明确要求全新隔离环境时，才声明 `ALIYUN::NAS::FileSystem`；新建前先按 [NAS 可用区查询](knowledge://clouds/aliyun/products/nas/nas-zone-query.md) 确认目标类型在目标地域的可用区支持。
- 复用既有文件系统后，网络接入与授权按需补充：挂载点见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)，权限见 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)，目录级管理见 [NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)；这些资源引用既有文件系统 ID，不要求重建文件系统。

## 保护边界与易错点

- 本数据源只读：不创建、不修改、不删除文件系统，不接管既有文件系统生命周期；从栈中移除该数据源或删除资源栈，不影响被查询的存量文件系统及其数据。需要变更或清理时才使用对应 `ALIYUN::NAS::*` 创建类型，并明确其生命周期影响。
- 类型名末段不是逻辑 ID，属性名也不是参数名：`DATASOURCE::NAS::FileSystems` 的末段 `FileSystems` 是类型名的一部分，复数表示批量查询（创建类型是单数的 `ALIYUN::NAS::FileSystem`），不是逻辑 ID 也不是默认参数名；“对应 NAS 的 FileSystems”指的是资源种类。需求写“另传/传入 `FileSystemId`”指定的是资源属性及其外部输入，不是给参数命名——只有需求明确写出参数名时才直接照用。逻辑 ID、参数名、输出名以需求明确给出的名称为准；未单独指定参数名时，按“资源逻辑 ID+属性原名”拼接命名（逻辑 ID `<逻辑ID>` 接收 `FileSystemId` 输入时参数名为 `<逻辑ID>FileSystemId`）。`Ref` 与 `Fn::GetAtt` 的目标（含第一个元素）必须指向模板中按该命名实际声明的参数与逻辑 ID，而不是类型名末段或属性原名。把类型名当逻辑 ID、把属性原名当参数名，会连带输入参数、资源属性与下游引用一起报错；报错先核对命名与引用目标是否为类型名尾部、裸属性名或另一资源的逻辑 ID，再查属性本身。
- 输入输出不要混用：`FileSystemIds`、`FileSystems` 是本数据源的返回属性；`ALIYUN::NAS::FileSystem` 的 `Fn::GetAtt` 仅返回 `FileSystemId`（单数）。出现类型或输出错误时，先核对实际声明的资源类型各自支持的返回属性，不要向创建资源索取列表属性，也不要把数据源输出当单个 ID 直接引用。`FileSystemIds` 是 List：即使按单个 `FileSystemId` 过滤，返回的仍是列表而非单个 ID 字符串；下游需要单个 ID 时取列表元素（如 `Fn::Select`）或直接透传原输入参数。
- 迁移改写既有模板时保留调用方的显式输出绑定：`FileSystemIds`（ID 列表）与 `FileSystems`（详情对象列表）都是本数据源合法的 `Fn::GetAtt` 属性，但数据结构不同。既有模板或下游已明确绑定其中一个时，不要因为另一个也合法就互换——互换后静态校验仍可能通过，下游拿到的数据结构却已改变，属于未被要求的变更。仅在需求明确要求改变输出内容时才更换输出属性，并同步核对下游引用；“属性合法”不等于“可以替换”。
- 输入参数报错时，逐项核对 `Ref` 绑定是否指向承载文件系统 ID 或类型的那个参数，而不是业务开关或另一资源的输入；开关类参数控制的是 `Condition`，不是查询过滤条件。无默认值的参数创建栈时必须传值。下游输出再核对引用的是数据源返回属性：要 ID 列表取 `FileSystemIds`，要详情取 `FileSystems`，不要用 `Ref` 引用数据源资源自身替代返回值。
- `Running` 只是创建挂载点等后续操作的状态前提；客户端能否实际读写还取决于挂载点、权限组与网络可达，见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md) 与 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- 查询结果只反映查询或上次刷新时刻的账号可见现状；模板静态校验通过只证明结构与引用正确，不证明云端状态、数据内容或迁移结果。本查询不承担数据搬迁，存量数据的迁移与一致性须另行安排并在目标环境核实。
- 本页取值来自官方文档，完整枚举与约束以官方资源定义为准，不要把摘录当校验白名单。

## 局部片段

以下为最小局部片段；占位符须替换为需求明确给出的逻辑 ID、参数名与输出名（未给出的参数名按逻辑 ID+属性原名拼接），不要默认取类型名末段 `FileSystems` 作逻辑 ID，也不要把属性原名当参数名；既有文件系统 ID 经无默认值的 String 参数传入：

```yaml
Resources:
  <文件系统查询逻辑ID>:
    Type: DATASOURCE::NAS::FileSystems
    Properties:
      FileSystemId: {Ref: <文件系统ID参数>}
      # RefreshOptions: Always  仅在需要栈更新时重读最新现状时写入；省略时默认 Never
```

```yaml
Outputs:
  <文件系统ID列表输出名>:
    Value:
      Fn::GetAtt: [<文件系统查询逻辑ID>, FileSystemIds]
```

按类型批量盘点时把 `FileSystemId` 换成 `FileSystemType`；需要状态、计费等详情时把输出属性换成 `FileSystems`。需求要求按条件启用查询时，用 `Fn::Equals` 声明条件，资源与输出写同一个 `Condition`，条件表达式与查询输入无关。需求限定只保留必要字段时，不主动补写可选过滤条件、刷新策略，也不给参数补写 `Description` 等未要求的可选字段。必填输入靠不设 `Default` 表达；`Required` 仅影响控制台必填展示、不参与参数验证，不必为表达必填而补写，参数属性完整清单见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## 官方来源

- `DATASOURCE::NAS::FileSystems`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems
- `ALIYUN::NAS::FileSystem`（创建类型对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
