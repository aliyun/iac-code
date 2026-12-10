# 管理 NAS 文件集

本页覆盖 `ALIYUN::NAS::Fileset` 的目录级管理决策，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。网络入口与客户端授权分别见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)、[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 何时采用

- 目标文件系统已存在，需要在其下按目录粒度创建管理单元（例如按业务、租户或工作负载划分目录并单独输出标识）时，声明 `ALIYUN::NAS::Fileset`。该能力常见于 CPFS 与 CPFS 智算版文件系统。
- 需要新的存储本体时，先创建或确定 `ALIYUN::NAS::FileSystem`；需要客户端访问时，另行创建或复用 `ALIYUN::NAS::MountTarget`。文件集不解决这两件事。

## 依赖与引用关系

- `FileSystemId` 必填，指向目标文件系统。同栈创建时用文件系统返回的 `FileSystemId`；复用已有文件系统时经无默认值 String 参数传入。
- `FileSystemPath` 必填，是文件集绝对路径；其父目录必须已经存在。模板编排不验证云端目录状态，部署前需确认路径条件。
- 文件集资源不含 VPC、交换机、权限组或挂载点字段，也不引用 `AccessGroup` 或 `MountTarget`。客户端仍通过挂载点域名接入，并由权限规则决定是否放行；创建文件集不替代挂载点，也不改变既有挂载关系。

## 字段条件

- `FileSystemId`：CPFS 文件系统 ID 以 `cpfs-` 开头，CPFS 智算版以 `bmcpfs-` 开头。ID 前缀与目标文件系统必须一致。
- `FileSystemPath`：以 `/` 开头和结尾，父目录须已存在；CPFS 路径长度为 2~1024 个字符（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)）。CPFS 智算版另有限深度、禁止嵌套等条件，使用前查阅[官方文件集文档](https://help.aliyun.com/zh/cpfs/cpfsonecs/developer-reference/api-nas-2017-06-26-createfileset-cpfs)。
- `Description`：可选，2~128 个字符，以英文字母或汉字开头，不能以 `http://` 或 `https://` 开头；允许更新。
- 其他部署模式的条件必选项以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)为准，不把本页字段列表当作完整 schema。

## 输出与复用判断

- `Fn::GetAtt` 可取 `FsetId`、`FileSystemId`、`FileSystemPath`：需要文件集标识时取 `FsetId`，另两个用于回显所属文件系统与路径。
- 已有文件系统只需目录管理时，仅声明文件集，不新建 `FileSystem`、`MountTarget` 或权限组；文件系统同栈创建时，文件集在其后引用 `FileSystemId`。
- 实际 ID 与路径回显在部署成功后取得；离线阶段只能核对引用是否指向已声明资源和合法返回属性，不能验证云端父目录是否存在。

## 易错边界

- 把文件集当挂载点使用：它不返回 `MountTargetDomain`，也不改变既有挂载关系。
- 父目录不存在、路径未以 `/` 开头和结尾，或文件系统 ID 与目标类型前缀不符，会在部署阶段失败；这些前置条件由调用方输入和既有环境保证。
- 误以为创建文件集会同时创建网络、权限或挂载资源。

## 官方依据

- [ALIYUN::NAS::Fileset](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)
- [CPFS 与 CPFS 智算版文件集前置条件](https://help.aliyun.com/zh/cpfs/cpfsonecs/developer-reference/api-nas-2017-06-26-createfileset-cpfs)
