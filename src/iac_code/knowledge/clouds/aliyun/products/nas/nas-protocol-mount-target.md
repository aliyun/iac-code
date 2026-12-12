# 为 CPFS 协议服务配置导出目录

本页覆盖 `ALIYUN::NAS::ProtocolMountTarget` 的配置条件、依赖、输出与常见故障排查，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。启用协议服务见[为 CPFS 文件系统启用 NFS 协议服务](knowledge://clouds/aliyun/products/nas/nas-protocol-service.md)，目录级管理见[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)，客户端授权见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 何时采用

- 既有 CPFS 文件系统已启用 NFS 协议服务，需要把其中一个**已存在**的文件集或目录导出给 VPC 内客户端经 NFS 挂载时，声明 `ALIYUN::NAS::ProtocolMountTarget`。协议服务只启用协议接入能力，导出目录才是具体目录的挂载入口，返回协议挂载域名 `ProtocolMountTargetDomain`。
- 本资源不创建文件系统、协议服务、文件集、目录、VPC、交换机或权限组。协议服务尚未创建时先按协议服务专题启用；导出对象是尚不存在的文件集时，先经 `ALIYUN::NAS::Fileset` 创建或确认云端已有；导出对象是普通目录时，确认该目录已在 CPFS 上存在。
- 通用型与极速型文件系统的常规 NFS/SMB 挂载入口用 `ALIYUN::NAS::MountTarget`，见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)；两类挂载域名不要混用。

## 导出对象：FsetId 与 Path 二选一

- `FsetId` 与 `Path` 单独看均可选，但**必须且只能指定其一**；同时填写或两者都不填都是模板阶段就应拦下的配置错误。两者均不可更新。
- `FsetId`：目标文件集必须已存在；一个文件集只允许创建一个导出目录。同栈创建文件集时用 `Fn::GetAtt` 取其 `FsetId`，同时建立创建顺序依赖；复用时经无默认值 String 参数传入。
- `Path`：目标必须是 CPFS 上的已有目录；同一目录只允许创建一个导出。使用 UTF-8 编码，长 1~1024 个字符，必须以正斜线（`/`）开头和结尾，根目录为 `/`。
- 目标存在性与唯一性是云端状态，模板静态检查发现不了重复导出；创建前先查现有导出，再决定复用还是调整对象。官方按文件集与目录分别限制唯一性，文件集与其路径是否按同一对象判定未见摘录展开，存疑时在云端核对。

## 依赖与更新边界

- `FileSystemId`、`ProtocolServiceId`、`VpcId`、`VSwitchId` 必填且创建后不可更新，分别指向目标 CPFS 文件系统、该文件系统上已启用的协议服务，以及导出使用的专有网络与交换机。同栈创建时用 `Fn::GetAtt` 取文件系统的 `FileSystemId` 与协议服务的 `ProtocolServiceId` 建立依赖；复用时经无默认值 String 参数传入。
- 协议服务须属于该文件系统，VPC 须与协议服务及文件系统的网络一致（协议服务 VPC 一致性见协议服务专题），交换机须属于所填 VPC；离线只能核对引用表达式，一致性须云端确认。官方 schema 对非同城冗余（ZRS）存储冗余类型的文件系统另有 `VSwitchId` 与 `VpcId` 相关约束，本地摘录不完整，取值前查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolmounttarget)，不据摘录推断。
- `AccessGroupName` 可选且不可更新，省略时默认 `DEFAULT_VPC_GROUP_NAME`。默认权限组仍生效授权控制，是否放行目标客户端网段须云端核对，不能默认已放行；需自定义网段、读写或用户映射时，先按授权专题备好权限组与规则再显式传入组名，组是否存在、类型是否匹配导出网络须云端确认。
- `Description` 可选，是唯一允许更新的字段：长 2~128 个英文或中文字符，以大小写字母或中文开头，不能以 `http://` 或 `https://` 开头，可含数字、半角冒号（`:`）、下划线（`_`）或短划线（`-`）。
- 更换导出对象或网络不能靠栈更新原地完成：除 `Description` 外字段均不可更新，需按新取值另建导出，先处理同一目标已有导出的唯一性限制，规划旧导出下线与新导出的先后顺序，并评估删除重建对已挂载客户端的影响。

## 输出与局部片段

`Fn::GetAtt` 可取 `ExportId`（导出目录 ID）、`ProtocolMountTargetDomain`（协议挂载域名）、`FileSystemId` 与 `ProtocolServiceId`（回显所属对象）。客户端挂载使用 `ProtocolMountTargetDomain`，不是 `ExportId`。

导出对象二选一，属性层局部片段如下（非完整模板，参数须另行声明为无默认值 String，逻辑 ID 按实际替换）：

```json
"FsetId": { "Ref": "ExistingFilesetId" }
```

或

```json
"Path": "/export/data/"
```

栈输出局部示例：

```json
"ExportIdOutput": { "Value": { "Fn::GetAtt": ["Export", "ExportId"] } },
"ExportDomainOutput": { "Value": { "Fn::GetAtt": ["Export", "ProtocolMountTargetDomain"] } }
```

## 常见故障与排查顺序

先做离线可核对项，再查需云端确认项：

1. **离线静态核对（部署前修正）**：`FsetId` 与 `Path` 恰好指定其一；`Path` 以 `/` 开头和结尾、长 1~1024；四个必填字段齐全，引用指向已声明参数或同栈返回值；`Fn::GetAtt` 只用上列四个返回属性且指向已声明逻辑 ID；`Description` 格式合规；栈更新只改了 `Description`。
2. **云端部署前核对（离线无法验证）**：目标文件集或目录已存在；协议服务已创建、属于该文件系统且状态可用；同一文件集或目录尚无既有导出；`VpcId`/`VSwitchId` 与文件系统、协议服务网络匹配并满足官方存储冗余类型条件；显式或默认权限组存在且规则放行客户端网段。存在性、状态与既有导出经 NAS 控制台或查询接口核对，入口见[文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)。
3. **创建失败时**：先核对目标存在性与唯一性冲突（文件集或目录不存在、重复导出），再核对网络一致性与协议服务状态，最后核对权限组；报错信息对照官方资源定义定位，不把截断摘录当完整约束。
4. **栈更新失败或资源被意外替换时**：检查是否改动了不可更新字段（除 `Description` 外全部）；更换导出路径、文件集或网络都会触发，改为按新取值另建导出，必要时先处理旧导出。
5. **创建成功但客户端挂不上时**：部署成功不等于已挂载。用 `ProtocolMountTargetDomain` 作为挂载地址，逐项核对客户端网络可达性、NFS 客户端能力（协议服务专题标注仅支持 NFSv3）、权限组规则是否放行来源网段与导出目录状态；不要改用 `MountTarget` 的 `MountTargetDomain`，授权排查见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 易错边界

- `FsetId` 与 `Path` 同时填写，或两者都不填。
- 对同一文件集或目录重复创建导出。
- 把本资源当目录创建工具：目标文件集或目录必须先存在。
- 误以为栈更新可原地更换导出路径或网络。
- 目标路径写错，或 `Path` 缺少首尾 `/`、长度越界。
- 省略 `AccessGroupName` 后误以为没有授权控制，或以为默认权限组已放行客户端。
- 混淆 `ProtocolMountTargetDomain` 与 `MountTargetDomain`，或把 `ExportId` 当作 `FsetId` 使用。
- 把部署成功当作客户端已挂载成功。

## 官方依据

- [ALIYUN::NAS::ProtocolMountTarget](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolmounttarget)
- [ALIYUN::NAS::ProtocolService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice)
- [ALIYUN::NAS::Fileset](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)
- [ALIYUN::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup)
- [文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)
