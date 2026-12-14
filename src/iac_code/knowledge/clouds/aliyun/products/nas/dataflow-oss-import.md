# CPFS 数据流动的 OSS 导入与常见故障排查

返回产品入口：[文件存储 NAS](knowledge://clouds/aliyun/products/nas/nas.md)。本页适用于 `ALIYUN::NAS::DataFlow` 的选型、创建条件核对、资源标识与输出引用、自动更新排查、栈更新影响与常见报错；文件系统、文件集、挂载点与权限约束见入口页，CPFS 的 NFS 共享访问链路见[CPFS 协议服务的 NFS 共享访问](knowledge://clouds/aliyun/products/nas/protocol-service-nfs-access.md)。本页取值、默认值与可更新性依据官方 ROS 资源定义核对。

## 何时采用

- 已有 CPFS 文件系统及其 `ALIYUN::NAS::Fileset`，需要把同地域既有 OSS Bucket 的数据导入该文件集，或希望源端后续变化按策略自动进入 CPFS 时，创建数据流动。
- 该资源不创建 CPFS 文件系统、文件集或 OSS Bucket，也不提供客户端网络挂载能力；这些依赖须已存在或同栈先行创建。CPFS 的 NFS 共享访问仍走 `ALIYUN::NAS::ProtocolService` 与 `ALIYUN::NAS::ProtocolMountTarget`。
- 源端目前仅支持 OSS，且 OSS Bucket 必须为 CPFS 文件系统所在地域已存在的 Bucket。源端不是 OSS、Bucket 跨地域或尚未存在时，该资源不适用；不要把其他对象存储、跨地域 Bucket、对象 URL 或挂载点域名当作源端。

## 资源标识与输入绑定排查

- `ALIYUN::NAS::DataFlow` 是 ROS 类型名，只出现在资源 `Type` 中；栈内资源逻辑 ID 以模板 `Resources` 的实际键为准。调用方已指定数据流动标识时，参数前缀、`Ref` 目标、条件挂载与 `Fn::GetAtt` 第一项须与该标识一致，不要用类型末段、业务场景名或其他资源名顶替。
- 出现输入参数错误时按对象核对绑定：`FileSystemId` 绑定 CPFS 文件系统 ID；`FsetId` 绑定同一文件系统内 `ALIYUN::NAS::Fileset` 的 `FsetId`；`SourceStorage` 绑定同地域既有 OSS Bucket 的访问路径；`Throughput` 绑定本资源带宽数值。不要把 `Fileset` 的 `FileSystemPath`、挂载点域名、权限组名或协议服务输入填到这些字段。
- 参数类型跟随资源属性：`FileSystemId`、`FsetId`、`SourceStorage` 为 String，`Throughput` 为 Number/Integer，`AutoRefreshs` 为 List/Json。类型名与栈内资源名的通用辨析见[CPFS 协议服务的 NFS 共享访问](knowledge://clouds/aliyun/products/nas/protocol-service-nfs-access.md)。

## 创建条件与输入核对

- 绑定顺序：目标 CPFS 文件系统 → 目标文件集 → 数据流动。`FileSystemId` 与 `FsetId` 必填且不可更新，二者须指向同一个 CPFS 文件系统内的文件集；同栈创建时用 `Fn::GetAtt` 引用父资源返回值，既有对象用无默认值参数以 `Ref` 绑定。
- `FileSystemId`、`FsetId`、`SourceStorage`、`Throughput` 四项必填。`SourceStorage` 是 String 路径，按官方格式 `<storage type>://[<account id>:]<path>` 书写，常见形式为 `oss://<Bucket名称>`，路径部分只到 Bucket 名称，不要追加对象前缀；完整格式与 Bucket 命名限制以官方资源定义为准。不要写成 HTTP/HTTPS URL、控制台路径或 ARN。
- `Throughput` 必填且为 Integer，单位 MB/s，仅可取 `600`、`1200`、`1500`，并且必须小于目标文件系统 IO 带宽；取值不在三档内或不低于文件系统 IO 带宽时，创建会失败。创建前先核对当前文件系统 IO 带宽（可用 `DATASOURCE::NAS::FileSystem`、控制台或 API），没有满足条件的档位时先调整文件系统规格或重新评估方案。不要把文件系统 `Bandwidth` 或协议服务 `Throughput` 与数据流动 `Throughput` 混淆。
- `SourceSecurityType` 可选且不可更新，默认不启用安全保护访问；仅源端须安全保护访问时按官方定义配置 `SSL`。`Description` 可选、可更新，仅用于记录用途，字符细节见官方资源定义。

## 自动更新未导入的排查清单

- `AutoRefreshPolicy` 默认 `None`：源端数据更新不会自动导入 CPFS，只能通过数据流动任务手动导入。这是“数据没有自动同步”的第一核对点，不能仅靠等待解决。
- 期望自动导入时同时核对两件事：策略显式设为 `ImportChanged`，并在 `AutoRefreshs` 中配置 `RefreshPath` 自动更新目录。只改策略而未配置目录，或 `AutoRefreshs` 为空、`RefreshPath` 为空，都不能达到自动导入目的；`RefreshPath` 的完整路径约束以官方资源定义为准。
- `AutoRefreshInterval` 单位为分钟，取值范围 `5~525600`，默认 `10`。间隔只决定检查频率；确认已等待到当前间隔且源端变更位于已配置目录内，再判断任务状态，不要未核实就反复调大间隔。
- 配置仍正确但未同步时，回到创建条件复核 OSS Bucket 同地域且已存在、`SourceStorage` 路径、文件系统与文件集归属，再查看数据流动任务状态；不要把默认 `None` 或未配置目录的问题归因于挂载网络或权限规则。
- 自动更新相关属性不可原地更新：创建时漏配后在栈更新中补启，属于变更不可更新项，应按替换影响评估，而不是当作平滑开关。

## 栈更新与替换判断

- 仅 `Throughput` 与 `Description` 允许更新；仅调传输带宽或描述时可按可更新属性处理。`Throughput` 更新后仍须是三档之一且小于当前文件系统 IO 带宽；`Description` 完整字符限制见官方定义。
- `FileSystemId`、`FsetId`、`SourceStorage`、`SourceSecurityType`、`AutoRefreshPolicy`、`AutoRefreshInterval` 与 `AutoRefreshs` 均不可更新。变更其中任何一项都不是原地调参，而应按替换影响评估：`DataFlowId` 可能变化，下游 `Fn::GetAtt` 引用与导入安排须重新核对。
- 更换源端 Bucket、文件集、文件系统、安全类型或自动更新配置时，先确认业务可接受重建与导入中断，再按新建替换、引用切换与回滚规划提交栈更新。误把不可更新项当作平滑调参，会导致部署失败或意外替换。

## 输出与常见报错

- 创建资源可用输出为 `DataFlowId` 与 `FileSystemId`，经 `Fn::GetAtt` 读取；读取数据流动 ID 写作 `{"Fn::GetAtt": ["<资源标识>", "DataFlowId"]}`，第一项按「资源标识与输入绑定排查」核对，是模板 `Resources` 中的实际资源标识，不是类型末段 `DataFlow`。`DataFlowId` 是本资源返回属性，不是输入属性，也不能由 `Fileset` 的 `FsetId`、`DATASOURCE::NAS::FileSystem` 的查询字段或其他资源的返回值替代；不要用 `Ref` 引用资源自身或输入参数回显代替返回值，不臆造清单外的输出名。
- 创建报错先分两类：带宽错误核对三档取值与文件系统 IO 带宽；源端错误核对仅 OSS、同地域既有 Bucket、官方路径格式与 Bucket 命名限制。
- 类型或输出错误时区分创建与只读查询各自支持的返回属性：本资源仅上述两项；`DATASOURCE::NAS::FileSystem` 用于查询文件系统配置，不能替代本资源返回的 `DataFlowId`，两套返回清单不可互换。输出引用与指定资源失配时，先回查 `Resources` 键与 `Fn::GetAtt` 第一项，再查返回属性名，并同步核对参数前缀与 `Ref` 目标。

## 官方资料

- `ALIYUN::NAS::DataFlow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow
- `ALIYUN::NAS::Fileset`（前置依赖）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- `ALIYUN::NAS::FileSystem`（IO 带宽来源）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `DATASOURCE::NAS::FileSystem`（读取当前文件系统配置）：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem
