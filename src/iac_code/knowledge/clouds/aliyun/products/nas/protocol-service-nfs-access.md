# CPFS 协议服务的 NFS 共享访问

返回产品入口：[文件存储 NAS](knowledge://clouds/aliyun/products/nas/nas.md)。本页适用于 `ALIYUN::NAS::ProtocolService` 的选型、绑定核对与栈更新变更决策；文件系统、挂载点与权限约束见入口页。本页的必填项、单值取值、可更新性与返回属性已按官方资源定义核对，可直接据此编排；只有本页未覆盖的属性或取值才需要打开文末官方链接。

## 何时采用

- 已有或同栈创建的 CPFS 文件系统需要供 VPC 内 ECS 等客户端经 NFS 共享访问时，创建协议服务并绑定网络。它是创建资源，由栈新建协议服务，不是只读查询，也不创建文件系统本体。
- 协议类型仅 `NFS`（默认值），官方资源定义注明仅支持 NFSv3，客户端按 NFSv3 准备；需要 SMB 或其他协议访问时该类型不适用。规格仅 `General`（默认值）；完整取值以官方资源定义为准，不要臆造枚举。
- 通用型、极速型 NAS 的网络接入走 `ALIYUN::NAS::MountTarget`，不要用协议服务替代；`ALIYUN::NAS::Fileset` 只是 CPFS 内的管理单元，不提供网络访问。三者职责不同，不可互相替代。
- 协议服务已由控制台或其他栈交付时直接复用，不要在栈内重复创建；同栈创建时把文件系统、网络与协议服务的依赖顺序一并规划。

## 先分清类型名、栈内资源名与返回属性名

- `ALIYUN::NAS::ProtocolService` 是 ROS 类型名，只出现在资源的 `Type` 中；类型末段 `ProtocolService` 不是栈内资源名。
- 资源逻辑 ID 以调用方的逐项映射句为准：形如「<标识符> 对应 <产品> 的 <类型>」的句子里，“对应”前面的标识符就是栈内资源逻辑 ID，须逐字原样保留（通常是英文标识符），“对应……的”后面才是类型。这句话是在给资源命名，不是在描述输出、导出或条件；即使某个输出名以同一标识符开头或与之形近，输出与资源仍是两个对象，输出名由输出句另行指定，二者不可互相顶替，更不能据此断定“题面没给资源名”。
- 开头「请为<业务场景>选择/创建……」只是场景背景，不是命名指令：不要把中文场景名翻译成英文自造逻辑 ID，也不要用场景名或类型末段顶替映射句已明确给出的标识符。只有调用方确实没有给出任何标识符时，才自行取名，并在参数、资源与输出中全程保持一致。
- 参数名与输出里 `Fn::GetAtt` 的第一个元素都由这个逻辑 ID 派生；调用方要求按逻辑 ID 拼接属性原名命名参数时逐字拼接。用自造名或类型末段顶替明确给定的逻辑 ID，会让资源、参数、输出三处引用整体错位：即使五个必填属性与取值都写对、新名字内部自洽，条件挂载与输出引用仍与调用方指定对象失配。调用方明确给定的资源逻辑 ID、参数名与引用目标必须逐项原样保留。
- `ProtocolServiceId` 是返回属性名（协议机集群 ID），与类型名形近但不是资源名；`Fn::GetAtt` 第二项写它，第一项写资源名。
- 编排与回读顺序：先在映射句中锁定逻辑 ID，再核对参数名与 `Ref` 目标，最后核对输出 `Fn::GetAtt` 的两项，三者用的是同一个逻辑 ID；发现资源名与映射句标识符不一致时，以映射句为准把资源、参数与下游引用整体改齐，而不是只改一处。

## 必填与 VPC 一致性核对清单

创建前逐项核对，以下五项全部必填、均为 String：

- `FileSystemId`：目标 CPFS 文件系统 ID，CPFS 文件系统 ID 以 `cpfs-` 开头。同栈创建用 `Fn::GetAtt` 引用 `FileSystem` 返回的 `FileSystemId`，既有系统用无默认值参数以 `Ref` 绑定。确认传入的是文件系统 ID，不是挂载点域名（`MountTargetDomain`）、权限组名（`AccessGroupName`）或文件集路径等其他资源的标识。
- `VpcId`：必须与文件系统所属 VPC 保持一致。不要默认业务 VPC 就是文件系统 VPC，创建前经控制台或相应查询接口核实文件系统实际网络归属。误绑不一致的 VPC 直接违背官方约束，协议服务与文件系统不在同一网络，必须在创建前排除该误配。
- `VSwitchId`：协议服务接入的交换机，须属于上述 VPC，与文件系统网络匹配。
- `ProtocolType`：仅 `NFS`（默认值），官方资源定义给出单值 `AllowedValues: ["NFS"]`。
- `ProtocolSpec`：仅 `General`（默认值），官方资源定义给出单值 `AllowedValues: ["General"]`。

默认值不等于可省略：协议与规格在 ROS 中仍是必填属性，即使取值等于服务默认值，属性也必须显式出现，不能省略后依赖服务默认值。显式出现不等于硬编码字面值：调用方要求外部输入逐项绑定无默认值参数时，五项必填属性（含协议与规格）各自以 `Ref` 绑定一个无默认值参数，协议与规格的单值限制写在对应参数的 `AllowedValues`（分别仅 `NFS`、`General`）上，由参数把指定取值落到属性。`AllowedValues` 是参数声明字段，不能写在资源属性上；在要求逐项参数化的交付里把协议、规格写成字面值、省去对应参数，会同时违背参数清单与属性绑定两方面的输入约定。仅在调用方不要求参数级取值限制或逐项参数化时，才把协议、规格写成属性字面量。

必填且无默认值就不加 `Default`：调用方要求属性绑定参数为必填、无默认值时，该约束覆盖全部五个必填属性的绑定参数，也包括协议、规格这两个单值限制参数——唯一合法取值由 `AllowedValues` 约束，取值由部署方传入，不要因只有一个合法取值就附加 `Default`；加了默认值会把必填输入变成可省略输入，违背调用方的绑定要求。

必填由无 `Default` 表达，不靠 `Required`：官方参数语法中 `Required` 是合法的可选字段，但仅在前端体现必填显示效果，“并不影响参数的验证”；创建栈时未传参数值且无 `Default` 才会报错，这才是必填约束的落点，它也不是资源定义“必须”列的对应字段。把资源必填标记翻译成参数 `Required: true` 不会使参数必填；调用方限定参数只保留指定字段时，`Required` 与多余的 `Description` 等元数据同属约定之外的声明，应删去，只保留 `Type` 及被明确要求的 `AllowedValues`、`NoEcho` 等字段。完整参数声明字段见文末 ROS 参数语法链接。

可选项：`Throughput` 为 Integer 带宽，单位 MB/s，不要与 `ALIYUN::NAS::FileSystem` 的 `Bandwidth`（文件系统带宽）混淆，两者分属不同资源、不可互换；`Description` 为 2~128 个字符，以大小写字母或中文开头，不能以 `http://`、`https://` 开头，可含数字、半角冒号、下划线与短划线。

## 不可更新项的变更决策

- 除 `Description` 外，`FileSystemId`、`VpcId`、`VSwitchId`、`ProtocolType`、`ProtocolSpec`、`Throughput` 均不可更新。
- 在栈更新中修改规格、带宽、交换机或文件系统绑定不是原地修改，会触发资源替换：`ProtocolServiceId` 随之变化，下游引用与客户端访问需重新核对。提交变更前确认业务可接受重建与访问中断；只调整描述可原地更新。
- 漏读该约束的典型后果：把改 `Throughput`、`ProtocolSpec` 或 `VSwitchId` 当作平滑调参提交，实际引发协议服务重建与访问中断。带宽或网络位置确需变化时，按新建替换并切换引用规划，而非直接改属性。

## 输出与排查

- 输出经 `Fn::GetAtt` 读取，创建资源返回 `ProtocolServiceId`（协议机集群 ID）与 `FileSystemId`。读取协议服务 ID 写作 `{"Fn::GetAtt": ["<资源逻辑 ID>", "ProtocolServiceId"]}`；不要用 `Ref` 引用资源自身或输入参数回显代替返回值，也不要臆造返回清单外的输出名。输出对象也只写调用方要求的取值与条件（`Value`、`Condition`），不要附加官方输出语法之外臆造的导出或名称字段。
- 输入参数报错时逐项核对：五个必填属性是否都有明确绑定，且绑定形式符合调用方的输入约定（要求逐项参数化时，协议与规格也绑定参数，单值限制落在参数 `AllowedValues` 上并由属性 `Ref` 绑定，只写属性字面量无法表达参数级取值限制，见上文核对清单）；要求无默认值的参数是否被附加了 `Default`，或被附加了仅影响前端显示、不参与验证的 `Required` 等约定外元数据字段（必填由无 `Default` 表达，见上文核对清单）；调用方明确指定的资源逻辑 ID、参数名与引用目标是否逐项原样保留，是否把开头的业务场景描述误当资源名、或把映射句中的标识符误当输出名，资源名与由其派生的参数名、`Fn::GetAtt` 目标是否按上文“先分清类型名、栈内资源名与返回属性名”逐项对齐；既有对象是否用无默认值参数以 `Ref` 绑定、同栈父资源是否用 `Fn::GetAtt`，`Throughput` 是否按 Integer 声明，是否误把另一资源（如 `FileSystem`、`MountTarget`）的输入套到协议服务上；修正绑定后同步核对下游引用。
- `FileSystemId` 双重身份：`Properties.FileSystemId` 是创建入参，`Fn::GetAtt` 的 `FileSystemId` 是返回属性，二者不可混淆。
- 类型或输出报错时区分创建与只读查询：本资源可用输出仅 `FileSystemId` 与 `ProtocolServiceId`；`DATASOURCE::NAS::FileSystem` 的返回清单是另一套字段，两套不可互换引用。

## 官方资料

- `ALIYUN::NAS::ProtocolService`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice
- `ALIYUN::NAS::FileSystem`（CPFS 网络与带宽输入对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `ALIYUN::NAS::Fileset`（CPFS 管理单元对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- ROS 模板 Parameters 参数语法（`Required` 仅前端显示、必填由无 `Default` 表达）：https://help.aliyun.com/zh/ros/user-guide/overview-10
