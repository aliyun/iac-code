# 迁移 NAS 生命周期策略并保护既有数据

本页说明 `ALIYUN::NAS::LifecyclePolicy` 在既有通用型 NAS 已承载业务数据、需将控制台生命周期配置纳入 ROS 编排时的选择与保护边界，返回[文件存储 NAS 主入口](knowledge://clouds/aliyun/products/nas/nas.md)。这里的“迁移”是配置纳管或按原配置新建策略，不是重建文件系统或搬迁文件。文件集、挂载点和 CPFS 数据导入分别使用对应资源，不由本策略替代。

## 何时采用

- 需要按未访问时间把通用型 NAS 标准存储中的冷数据转储到 `InfrequentAccess` 或 `Archive` 时采用。策略不是 `Fileset`，也不创建 `FileSystem`、`MountTarget` 或 OSS 到 CPFS 的 `DataFlow`。能力边界见[管理生命周期策略](https://help.aliyun.com/zh/nas/user-guide/manage-a-lifecycle-policy)。
- [ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-lifecyclepolicy)的 `FileSystemId` 仅支持通用型 NAS；不要把极速型、CPFS 或 AgenticFS 的 ID 直接传入。NAS API 的支持范围更新不代表 ROS 已同步支持，其他形态须先用 [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 核对。目标路径须满足 [CreateLifecyclePolicy](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createlifecyclepolicy) 的要求：以 `/` 开头，且是挂载点中真实存在的路径。创建策略不会补建目录；既有挂载点已能访问该目录时，无需为每条策略另建挂载点。
- 通用型并不等于都可配置：[CreateLifecyclePolicy](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createlifecyclepolicy)明确加密文件系统不支持生命周期管理，且每账号每地域最多 20 条策略，这不是单个文件系统的配额。[生命周期管理指南](https://help.aliyun.com/zh/nas/user-guide/manage-a-lifecycle-policy)还要求同一目录的归档规则未访问天数大于低频规则。迁移前应核对加密状态、存量策略和目录规则，避免达到配额、时间关系冲突或重复配置。
- [生命周期管理](https://help.aliyun.com/zh/nas/user-guide/lifecycle-management/)仅转储 64 KiB～4.88 TiB 的文件；归档存储最低存储时间为 60 天，提前删除、取回或缩小文件仍可能产生剩余时长费用。不能把创建策略直接等同于成本节省。

## 配置迁移与依赖引用

- 先用控制台或 [DescribeLifecyclePolicies](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-describelifecyclepolicies) 盘点既有 `FileSystemId`、策略名称、`StorageType`、`LifecycleRuleName` 和目录。该 API 可按 `FileSystemId`、`LifecyclePolicyName`、`StorageType` 筛选，但结果分页；迁移清单须遍历 `PageNumber`，不能把第一页当成全量。把同名配置写进模板不等于接管控制台资源；采用[资源导入](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)前须确认该类型的导入支持与标识符，未确认时按新增策略评估，不能假设同名即纳管。
- [ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-lifecyclepolicy)中 `FileSystemId`、`LifecyclePolicyName`、`LifecycleRuleName`、`StorageType` 均为必填 String；`Path` 是单个绝对目录的 String，`Paths` 是 1～10 个绝对目录的列表。[CreateLifecyclePolicy](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createlifecyclepolicy) 要求二者必须且只能填写一项；不要同时传入，不要把 `Paths` 拼成逗号分隔字符串，也不要把“后写字段优先”当作覆盖规则。完整管理规则、名称约束和当前字段定义以 ROS 类型元数据与 Create API 为准。
- 复用栈外文件系统时，只新增策略并通过无默认值 String 参数传入已有 ID，例如属性局部写 `FileSystemId: { Ref: ExistingFileSystemId }`；不要为配置策略重建文件系统。同栈先建 `ALIYUN::NAS::FileSystem` 时，用 `FileSystemId: { Fn::GetAtt: [NasFileSystem, FileSystemId] }` 建立依赖，目录仍须在策略创建前存在。
- `FileSystemId` 是文件系统 ID，不是文件集的 `FsetId`、挂载点的 `MountTargetDomain`，也不能直接接收 `DATASOURCE::NAS::FileSystems` 的列表输出。仅需给下游传已有 ID 时不必增加只读查询。
- 迁移调用方模板时，按明确交接关系逐字段绑定：`FileSystemId` 只使用调用方指定的既有文件系统输入，同栈创建则沿用上条的文件系统输出；`LifecyclePolicyName`、`LifecycleRuleName`、`Path`/`Paths`、`StorageType` 各用对应输入，保留其他参数声明不代表应将其接入本资源。按业务开关创建策略时，策略资源与引用其返回值的输出或下游使用同一 `Condition`，避免资源未创建却仍求值输出。
- 创建资源后的 `Fn::GetAtt` 仅使用 [ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-lifecyclepolicy)列出的 `LifecyclePolicyId` 与 `FileSystemId`；策略 ID 应引用 `LifecyclePolicyId`，不能用文件系统 ID 或输入参数代替。`DescribeLifecyclePolicies` 的 API 返回字段不等于 ROS 返回属性，不要在资源输出中猜测 `Path`、`StorageType` 或 `LifecyclePolicyName`。

## 更新与替换边界

- [ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-lifecyclepolicy)只把 `LifecycleRuleName` 标为可原地修改；`FileSystemId`、`LifecyclePolicyName`、`StorageType`、`Path`、`Paths` 应按创建期绑定处理，不要期待模板直接原地变更。部署前用 GetResourceType 核对当前 `UpdateType`，并通过更改集确认是否替换策略及 ID 是否变化。
- [ModifyLifecyclePolicy](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-modifylifecyclepolicy) 可接收 `Path`、`LifecycleRuleName`、`StorageType`，这是 NAS API 能力，不等于 ROS 各字段具有相同更新行为；模板更新始终以 ROS schema 和更改集为准。
- 只调整 `LifecycleRuleName` 时，可按 ROS 支持的原地更新处理，无须预设新旧策略替换。更改 `Path`/`Paths`、`StorageType` 等创建期绑定字段时，若更改集显示替换，可能改变 `LifecyclePolicyId` 并停止旧规则后续转储，应安排新旧策略衔接与既有低频/归档数据处理；删除或替换策略本身不会重建栈外文件系统，也不会清除已转储数据。

## 删除策略与删栈保护

- [DeleteLifecyclePolicy](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-deletelifecyclepolicy) 只删除策略，不删除其关联的文件系统，也不清除已转入低频或归档存储的数据；已转储数据仍保留并按所在存储类别计费，不会自动取回或恢复为标准存储。如需恢复标准存储并避免残余数据继续计费，按[官方操作](https://help.aliyun.com/zh/nas/user-guide/manage-a-lifecycle-policy)先完成数据取回，再删除策略；仅删除策略不会删除数据或免除相关费用。
- 栈外文件系统不是本栈资源，不会因本栈删栈而被删除；策略按自身 `DeletionPolicy` 处理。文件系统与策略同栈时，文件系统是独立受管资源：若删栈后仍需保留文件系统和数据，应在删除或移除前给 `ALIYUN::NAS::FileSystem` 设置 `DeletionPolicy: Retain`，并检查更改集，不能只给策略设置保留。
- 若删栈后还要求策略继续自动转储，策略自身也须设置 `DeletionPolicy: Retain`；只保留文件系统而删除策略，会停止后续自动转储。`Retain` 的语义见 [ROS Resources](https://help.aliyun.com/zh/ros/user-guide/resources)。保留策略也不能挽救被删除的同栈文件系统。
- 保留文件系统不等于保留访问链路；挂载点、权限组或协议服务是否仍存在须按各自资源归属和删除策略分别检查。`DeletionPolicy: Retain` 也不是数据备份，不能阻止人工或其他 API 删除，重要数据仍需独立的备份与恢复方案。

## 创建失败与重试

- [CreateLifecyclePolicy](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createlifecyclepolicy) 返回 `OperationDenied.FileSystemNotSupportedForLifecycle` 或 `OperationDenied.EncryptedFileSystemNotSupportedForLifecycle` 时，分别核对文件系统类型和加密状态；`InvalidParameter.PathOrPaths` 时检查是否遗漏 `Path`/`Paths`，并复核二者不得同传；`InvalidParameter.PathsNumberExceed` 表示超过 10 个目录，`OperationDenied.LifecyclePolicyCountLimitExceeded` 表示达到账号地域配额。先修正对应输入或评估存量策略，再重试；这些支持范围、参数或配额错误不应靠原样重试或重建既有文件系统处理。

## 离线核对与云端验证

离线可检查类型是否准确、必填参数是否来自调用方，以及每个属性的 `Ref` 是否绑定本策略的对应输入；重点核对 `FileSystemId` 的来源、同栈 `Fn::GetAtt` 是否读取文件系统的 `FileSystemId`、`Path`/`Paths` 是否二选一，以及输出是否使用支持的返回属性。还要分别检查策略和文件系统的 `DeletionPolicy` 是否符合保留目标。

目录是否真实存在、策略命中与转储结果、实际费用、更新是否替换及删栈后的数据状态，均须在目标地域和账号中通过更改集与云端操作验证，不能由模板语法检查代替。
