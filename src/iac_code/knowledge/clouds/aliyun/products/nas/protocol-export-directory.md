# CPFS 协议服务导出目录的对象选择与变更

返回产品入口：[文件存储 NAS](knowledge://clouds/aliyun/products/nas/nas.md)。本页适用于 `ALIYUN::NAS::ProtocolMountTarget` 的选型、导出对象决策与栈更新变更判断；协议服务本身的创建、VPC 一致性核对与 NFSv3 客户端约束见[CPFS 协议服务的 NFS 共享访问](knowledge://clouds/aliyun/products/nas/protocol-service-nfs-access.md)，文件系统、挂载点与权限约束见入口页。本页必填项、二选一条件、可更新性与返回属性已按官方资源定义核对，可直接据此编排与回读，不必再为这些已核对事实发起文档搜索或网页抓取做二次核实；仅本页未覆盖的属性细节才打开文末官方链接。

## 何时采用

- CPFS 文件系统已创建协议服务（同栈或既有），需要把某个既有文件集或 CPFS 既有目录导出，供绑定 VPC 内的 NFS 客户端访问时，创建协议服务导出目录。协议服务本身不导出任何目录：只建协议服务不建导出目录，客户端仍无可挂载对象。
- 它是创建资源，由栈新建导出目录，不是只读查询；不创建文件系统、文件集或协议服务本体，这些依赖须已存在或同栈先行创建。
- 与其他类型的分工：`ALIYUN::NAS::MountTarget` 负责通用型/极速型 NAS 的网络接入；`ALIYUN::NAS::ProtocolService` 只创建协议服务集群；`ALIYUN::NAS::Fileset` 只是 CPFS 内的管理单元。四者不可互相替代。客户端挂载用的域名来自本资源的 `ProtocolMountTargetDomain`，不是 `MountTarget` 的 `MountTargetDomain`。

## 先锁定资源逻辑 ID，再派生参数与引用

- `ALIYUN::NAS::ProtocolMountTarget` 是 ROS 类型名，只出现在资源的 `Type` 中；类型末段 `ProtocolMountTarget` 不是栈内资源名，也不是默认取名。
- 资源逻辑 ID 以调用方的逐项映射句为准：形如「<标识符> 对应 <产品> 的 ProtocolMountTarget」的句子里，“对应”前面的标识符就是栈内资源逻辑 ID，须逐字原样保留（通常是英文标识符），“对应……的”后面才是类型。这句话是在给资源命名，不是在描述导出对象或输出；即使某个输出名以同一标识符开头或与之形近，输出与资源仍是两个对象，输出名由输出句另行指定，不能据此断定“调用方没给资源名”。开头的业务场景句只是背景，不要据其中译自造英文名，也不要用场景名或类型末段顶替映射句已给出的标识符；只有调用方确实未给任何标识符时才自行取名，并在参数、资源与输出中全程保持一致。通用的类型名/资源名/返回属性名辨析与取名规则，另见[CPFS 协议服务的 NFS 共享访问](knowledge://clouds/aliyun/products/nas/protocol-service-nfs-access.md)的「先分清类型名、栈内资源名与返回属性名」一节。
- 参数名、资源条目及其 `Condition` 挂载与下游引用都由同一个逻辑 ID 派生：调用方要求按逻辑 ID 拼接属性原名命名参数时逐字拼接（如 `<逻辑ID>FileSystemId`），`Ref` 目标用该参数名；输出 `Fn::GetAtt` 的第一元素写该逻辑 ID，读取导出 ID 时第二元素写 `ExportId`。用类型末段或自造名顶替明确给定的逻辑 ID，会让资源、参数、条件挂载与输出引用整体错位：即使四项必填与 `FsetId` 的取值都写对、新命名内部自洽，条件与输出仍与调用方指定对象失配。
- 回读顺序：先在映射句中锁定逻辑 ID，再核对参数名、`Ref` 目标与资源/输出的条件挂载对象，最后核对输出 `Fn::GetAtt` 的两项，全链用的是同一个逻辑 ID；发现资源名与映射句标识符不一致时，以映射句为准把资源、参数与下游引用整体改齐，而不是只改一处。

## 依赖与必填绑定

- 依赖顺序：CPFS 文件系统 → 协议服务 → 导出目录；走文件集导出时文件集也须已存在。同栈创建时 `FileSystemId`、`ProtocolServiceId` 用 `Fn::GetAtt` 引用父资源返回属性，`FsetId` 引用 `ALIYUN::NAS::Fileset` 返回的 `FsetId`；既有对象用无默认值参数以 `Ref` 绑定。
- 外部输入参数保持最小声明：绑定必填属性的参数只需 `Type: String` 且无 `Default`，必填由无默认值表达。调用方限定参数只保留指定字段时，`Description`、`Required` 等约定外元数据应删去，只保留 `Type` 及被明确要求的 `AllowedValues`、`NoEcho` 等字段；`Required` 仅影响前端必填显示、不参与验证，写上它不会使参数必填，多余的 `Description` 同样违背字段限定。参数声明完整语法见文末 ROS 参数语法链接。
- 四项必填、均为 String 且均不可更新：`FileSystemId`（CPFS 文件系统 ID，以 `cpfs-` 开头）、`ProtocolServiceId`（协议服务 ID，确认不是文件系统 ID 或挂载点域名）、`VpcId`（协议服务导出的专有网络 ID）、`VSwitchId`（导出目录的交换机 ID，须属于该 VPC）。客户端经绑定的 VPC/交换机访问导出；协议服务的 VPC 须与文件系统 VPC 一致（见协议服务专题），创建前核实文件系统与协议服务的实际网络归属，不要默认业务 VPC 就是文件系统 VPC。官方 `VSwitchId` 描述含与文件系统存储冗余类型（是否 ZRS）相关的条件，本页依据的摘录不完整；涉及非 ZRS 文件系统时打开官方资源定义核对该条件，不要据摘录推断。
- 官方页面暂不可达（如域名解析失败）属环境限制：文档搜索与网页抓取会同样失败，不要对已核对事实发起或重试网络查询，直接按本页编排并完成回读；仅摘录不完整的条件（如 `VSwitchId` 与 ZRS 的关系）需改经 ROS GetResourceType 读取资源 schema 或官方资源定义核对，不据摘录推断。

## 导出对象：FsetId 与 Path 必须二选一

- `FsetId` 与 `Path` 必须且只能指定一个：同时填写或都不填均违背官方约束，是本资源最常见的输入错误。
- 选 `FsetId`：目标文件集必须已存在；一个文件集只允许创建一个导出目录。已按文件集做管理单元组织数据时选这条路。
- 选 `Path`：必须是 CPFS 上已存在的目录；同一目录只允许创建一个导出。路径长度 1~1024 个字符，UTF-8 编码，必须以正斜线（/）开头和结尾，根目录为 `/`。只需导出某个既有目录、未建文件集时选这条路。
- 唯一性先核实：创建前确认目标文件集或目录是否已有导出，避免重复创建导致部署失败；需要复用既有导出时读取其信息，不要在栈内再建一个；需要更换导出对象时按下文替换决策规划，而不是再建一个重复导出。

## 可选项与更新决策

- `AccessGroupName` 可选、不可更新，默认 `DEFAULT_VPC_GROUP_NAME`；需要自定义授权时先建权限组与规则（见入口页 `AccessGroup`/`AccessRule` 说明），再在创建导出时显式指定既有权限组名。
- `Description` 是唯一可更新属性：2~128 个英文或中文字符，以大小写字母或中文开头，不能以 `http://`、`https://` 开头，可含数字、半角冒号（:）、下划线（_）或短划线（-）。
- 替换决策：`FsetId`、`Path` 与四项必填绑定均不可更新。更换导出对象、网络绑定或文件系统/协议服务绑定都不是原地修改，会触发资源替换，`ExportId` 与 `ProtocolMountTargetDomain` 随之变化，下游引用与客户端挂载配置需重新核对。提交变更前确认业务可接受重建与访问中断，按新建替换并切换引用规划；只调整描述可原地更新。误以为可原地改绑网络会导致部署失败或意外替换。

## 输出读取与排查

- 输出经 `Fn::GetAtt` 读取，可用返回属性为 `ExportId`（导出目录 ID）、`FileSystemId`、`ProtocolServiceId`、`ProtocolMountTargetDomain`（协议挂载目标域名）。读取导出 ID 写作 `{"Fn::GetAtt": ["<资源逻辑 ID>", "ExportId"]}`；不要用 `Ref` 引用资源自身，也不要用输入参数回显代替返回值，不臆造清单外的输出名。
- `ExportId` 是返回属性，不是输入属性；`FileSystemId`、`ProtocolServiceId` 具双重身份：`Properties` 中是创建入参，`Fn::GetAtt` 中是返回属性，二者不可混淆。
- 输入参数报错时逐个资源核对：先按「先锁定资源逻辑 ID」一节确认资源名取自调用方映射句而非类型末段，再核对调用方明确指定的绑定与引用目标是否原样保留、其余参数是否按约定的命名规则（如按逻辑 ID 拼接属性原名）派生、下游引用是否同步；四项必填是否都有明确绑定；`FsetId` 与 `Path` 是否恰好填了一个；要求无默认值的参数是否被附加了 `Default`，或被附加了 `Description`、`Required` 等约定外元数据（见上文最小声明规则）；是否误把另一资源的输入套到本资源（如 `ProtocolService` 的 `ProtocolType`/`ProtocolSpec`、`MountTarget` 的 `NetworkType` 都不是本资源属性）。修正绑定后同步核对下游引用。
- 类型或输出报错时区分创建与只读查询各自支持的返回属性：本资源仅上述四项；`ALIYUN::NAS::ProtocolService` 创建只返回 `FileSystemId` 与 `ProtocolServiceId`，没有 `ExportId`；`DATASOURCE::NAS::FileSystem` 的查询返回是另一套字段。三套清单不可互换引用。
- 取得导出域名不等于客户端可挂载：还需网络可达、NFSv3 客户端与权限组规则配合（协议服务仅支持 NFSv3，见协议服务专题）。

## 官方资料

- `ALIYUN::NAS::ProtocolMountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolmounttarget
- `ALIYUN::NAS::ProtocolService`（前置依赖）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice
- `ALIYUN::NAS::Fileset`（导出对象对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- ROS 模板 Parameters 参数语法（`Required` 仅前端显示、必填由无 `Default` 表达）：https://help.aliyun.com/zh/ros/user-guide/overview-10
