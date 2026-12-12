# 从 OSS 向 CPFS 导入数据

本页覆盖 `ALIYUN::NAS::DataFlow` 的适用场景、前置条件、带宽档位与导入策略决策，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。文件集的创建与路径条件见[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)；CPFS 文件系统与带宽规划见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)；导入后供 VPC 内 NFS 客户端读取的导出决策见[为 CPFS 协议服务配置导出目录](knowledge://clouds/aliyun/products/nas/nas-protocol-mount-target.md)。

## 何时采用

- 已有 CPFS 文件系统（ID 以 `cpfs-` 开头）及其文件集，需要把同地域已存在的 OSS Bucket 中的数据导入 CPFS，供计算节点以文件方式读取（如训练数据集、HPC 输入数据）时，声明 `ALIYUN::NAS::DataFlow` 建立文件系统与源端存储之间的数据流动。
- 数据流动不创建文件系统、文件集或 OSS Bucket，也不提供挂载入口与客户端授权；这些能力分别由 `FileSystem`、`Fileset`、挂载点/协议服务与权限组承担。数据流动解决“数据进入 CPFS”，不解决“客户端访问 CPFS”。
- 源端目前仅支持 OSS，且 Bucket 须为该地域已存在的 Bucket；其他源端存储类型或跨地域 Bucket 不适用本类型，需求不符时另选数据迁移方案，不在本页推断替代能力。该类型按官方定义面向 CPFS，不据摘录推断其对通用型或极速型 NAS 的适用性。

## 依赖与前置条件

- `FileSystemId`、`FsetId`、`SourceStorage` 均必填且创建后不可更新：分别指向目标 CPFS 文件系统、其下已存在的文件集与源端访问路径。复用已有资源时经无默认值参数传入；同栈创建时用 `Fn::GetAtt` 取 `FileSystem` 返回的 `FileSystemId` 与 `Fileset` 返回的 `FsetId`，建立创建顺序依赖。
- `SourceStorage` 格式为 `<storage type>://<path>`：storage type 目前只支持 OSS，path 为 OSS Bucket 名称，即 `oss://<Bucket名称>`。英文资源 schema 另示可选账号 ID 前缀形式 `<storage type>://[<account id>:]<path>`，完整格式与跨账号用法以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow)为准。
- Bucket 命名须仅含小写字母、数字和短划线（-），以小写字母或数字开头和结尾，长度 8~128 个英文字符，UTF-8 编码，不能以 `http://` 或 `https://` 开头；且必须为该地域已存在的 Bucket，ROS 不代为创建 Bucket。Bucket 是否存在、是否同地域属云端前置条件，部署前先在云端确认，不要以模板校验通过代替源端可用性核对；`SourceStorage` 自身的长度等格式约束以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow)为准。
- `SourceSecurityType` 可选、不可更新：默认表示源端不需要通过安全保护方式访问；源端必须经安全保护访问时指定 `SSL`（通过 SSL 证书保护访问）。

## 带宽档位选择

- `Throughput`（Integer，必填，允许更新）：数据流动的传输带宽上限，单位 MB/s，仅 `600`、`1200`、`1500` 三档（官方完整枚举），不是连续可调值，不支持自定义取值。
- 传输带宽必须小于文件系统的 IO 带宽，等于也不满足；选择大于或等于文件系统 IO 带宽的档位会导致部署失败。选档前先确认目标 CPFS 的 IO 带宽：同栈创建 CPFS 时其 `Bandwidth` 必填，是 IO 带宽依据，见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)；复用既有 CPFS 时先用 `DATASOURCE::NAS::FileSystem` 查询其 `Bandwidth` 返回值核对，见[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)，不要凭 ID 前缀猜测带宽。
- 带宽不足或需降档时可直接更新 `Throughput`，无需重建数据流动；更新时同样受三档取值与 IO 带宽上限约束。

## 导入策略：手动还是自动

- `AutoRefreshPolicy` 可选、不可更新，默认 `None`：数据流动建好后，源端 OSS 的数据更新不会自动导入 CPFS，客户端持续读到导入时的旧数据；需要更新时通过数据流动任务手动导入。“创建数据流动成功”不等于“数据已导入”，更不等于“OSS 更新自动同步”。
- 需要持续跟随源端更新时，设 `AutoRefreshPolicy` 为 `ImportChanged`，并配置 `AutoRefreshs`（列表，不可更新）中的自动更新目录 `RefreshPath`（列表项内必填、不可更新）：CPFS 注册源端数据修改事件，检查该目录下源端数据的更新并自动导入。`RefreshPath` 默认为空，为空时源端任何数据更新都不会自动导入，仍需手动任务；只改策略不配目录等于没有自动更新。目录路径的长度与格式完整约束见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow)。
- `AutoRefreshInterval` 可选、不可更新，单位分钟，取值 5~525600，默认 10：CPFS 每隔该间隔检查目录内是否有数据更新，有则启动自动更新任务。自动导入存在最长约一个间隔的延迟，不是实时同步；按源端更新频率与业务可容忍的滞后选择。
- 决策：一次性或偶发批量导入，保持默认 `None` 并用手动任务触发导入；源端持续写入、需要 CPFS 跟随更新，选 `ImportChanged` 并显式配置 `RefreshPath`，按业务可接受的延迟设置间隔。策略、目录与间隔创建后均不可更新，创建前先定好一次性导入还是持续导入。
- 手动数据流动任务在 NAS 产品侧创建与管理，ROS 该资源只创建数据流动本身；任务操作入口见[文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)。

## 更新边界

- 仅 `Throughput` 与 `Description` 允许更新；`FileSystemId`、`FsetId`、`SourceStorage`、`SourceSecurityType`、`AutoRefreshPolicy`、`AutoRefreshInterval`、`AutoRefreshs` 创建后均不可更新。更换源端 Bucket、目标文件系统或文件集、调整导入策略都需删除重建数据流动，应一次规划到位，并评估删除旧数据流动对已有导入任务的影响。
- `Description` 可选、允许更新：2~128 个英文或中文字符，以大小写字母或中文开头，不能以 `http://` 或 `https://` 开头，可含数字、半角冒号（:）、下划线（_）或短划线（-）。

## 输出与易错边界

- `Fn::GetAtt` 可取 `DataFlowId`、`FileSystemId`：`DataFlowId` 标识数据流动供栈输出，`FileSystemId` 回显所属文件系统。`DataFlowId` 不是文件集 ID 或挂载域名，不能用于客户端挂载。
- 部署成功仅代表数据流动已创建，不代表数据已导入完成；导入进度与手动数据流动任务的操作入口见[文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)。
- 常见误判：以为建好数据流动即自动同步 OSS 更新（默认 `None` 不自动导入，未同时配置 `ImportChanged` 与 `RefreshPath` 时源端更新后客户端持续读到旧数据）；带宽档位等于或超出文件系统 IO 带宽，或填入三档之外的值，部署失败；Bucket 不在该地域、尚不存在或命名不合规；试图通过更新 `SourceStorage`、`FileSystemId` 或 `FsetId` 更换源端或目标（不可更新，需重建）。
- 把数据流动当挂载入口：客户端访问仍需挂载点或协议服务、导出目录与权限组，见上方相关专题。

## 官方依据

- [ALIYUN::NAS::DataFlow](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow)
- [ALIYUN::NAS::Fileset](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)
- [文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)
