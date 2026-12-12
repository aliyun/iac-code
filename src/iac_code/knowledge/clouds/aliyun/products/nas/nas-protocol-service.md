# 为 CPFS 文件系统启用 NFS 协议服务

本页覆盖 `ALIYUN::NAS::ProtocolService` 的适用条件、依赖、字段决策与输出引用，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。文件系统与挂载网络选型见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)，目录级管理见[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)，既有文件系统属性查询见[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)。

## 何时采用

- 已有 CPFS 文件系统需要让 VPC 内客户端经 NFS 协议访问时，声明 `ALIYUN::NAS::ProtocolService`。官方定义说明该类型用于创建 CPFS 文件系统的协议服务，协议类型 `NFS` 表示支持 NFS 协议访问。
- 该资源不创建文件系统、VPC 或交换机；存储与网络由既有资源或同栈其他资源提供。协议服务创建后，客户端实际接入还取决于运行环境中的网络、NFS 客户端与产品侧状态，不在返回属性中推断。
- 需要新的 CPFS 存储本体时，先创建或确定 `ALIYUN::NAS::FileSystem`，再让协议服务引用其 `FileSystemId`；协议服务不替代存储创建。
- 只需在既有文件系统下做目录级管理时，改用[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)；文件集不提供协议接入，两者解决不同问题，按需并存。
- 需要回显既有文件系统的存储类型、协议、可用区等属性时，配合[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)使用 `DATASOURCE::NAS::FileSystem`；协议服务只返回本页列出的两个标识，不承担属性查询。
- 通用型与极速型文件系统的常规 NFS/SMB 挂载入口按[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)使用 `ALIYUN::NAS::MountTarget`；协议服务的官方适用范围是 CPFS 文件系统，其他文件系统类型是否适用协议服务不在本页推断。

## 依赖与网络条件

- `FileSystemId` 必填且创建后不可更新，指向目标 CPFS 文件系统。复用既有文件系统时经无默认值 String 参数传入；同栈创建文件系统时用 `Fn::GetAtt` 取文件系统资源的 `FileSystemId` 建立依赖，不复制环境相关 ID。
- `VpcId` 必填且创建后不可更新，官方要求与文件系统 VPC 保持一致。同栈 CPFS 文件系统已声明 VPC 时，让协议服务沿用同一 VPC 来源；复用场景由调用方提供一致的 VPC ID。离线模板检查只能核对引用表达式，不能验证云端两处 VPC 是否真的相同。
- `VSwitchId` 必填且创建后不可更新。VPC 与交换机不由本资源创建，应由调用方传入或由同栈网络资源提供；交换机归属、可用区与客户端接入路径的匹配须在部署前用既有环境信息核对，云端一致性只能在部署或查询后确认。
- 需要核对既有文件系统的类型、协议或可用区等属性时，可配合 `DATASOURCE::NAS::FileSystem` 查询；该查询不能替代部署环境对 VPC 一致性的确认。

## 字段决策

- `ProtocolType` 必填且创建后不可更新，取值 `NFS`（默认值）。官方 GetResourceType 摘录另标注仅支持 NFSv3，客户端需具备相应 NFS 访问能力；完整定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice)为准。
- `ProtocolSpec` 必填且创建后不可更新，取值 `General`（默认值）。本页仅记录当前核实的取值，不把它当作完整规格枚举。
- `Throughput` 可选且创建后不可更新，Integer，单位 MB/s。仅在业务吞吐需求与可购规格已核实时填写；取值范围与地域支持不在本页推断。
- `Description` 可选且允许更新，是本资源唯一可更新字段。长度为 2~128 个英文或中文字符，必须以大小写字母或中文开头，不能以 `http://` 或 `https://` 开头，可包含数字、半角冒号（`:`）、下划线（`_`）或短划线（`-`）。
- 除 `Description` 外，身份、网络、协议、规格与吞吐字段均不可通过本资源更新；后续取值变化不能依赖栈内原地更新，先按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice)确认替代流程。
- 不要混淆两层协议字段：CPFS 文件系统自身的 `ProtocolType` 与协议服务的 `ProtocolType` 含义不同；文件系统形态与规格决策见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 局部片段与输出检查点

以下为可静态核对的局部片段，不是完整模板；逻辑 ID 与参数名按实际模板替换：

```json
"ExistingCpfsFileSystemId": { "Type": "String" },
"ProtocolServiceVpcId": { "Type": "String" },
"ProtocolServiceVSwitchId": { "Type": "String" }
```

```json
"ProtocolService": {
  "Type": "ALIYUN::NAS::ProtocolService",
  "Properties": {
    "FileSystemId": { "Ref": "ExistingCpfsFileSystemId" },
    "VpcId": { "Ref": "ProtocolServiceVpcId" },
    "VSwitchId": { "Ref": "ProtocolServiceVSwitchId" },
    "ProtocolType": "NFS",
    "ProtocolSpec": "General"
  }
}
```

栈输出或后续引用只使用官方返回属性：

```json
"ProtocolServiceIdOutput": { "Value": { "Fn::GetAtt": ["ProtocolService", "ProtocolServiceId"] } },
"ProtocolServiceFileSystemIdOutput": { "Value": { "Fn::GetAtt": ["ProtocolService", "FileSystemId"] } }
```

离线可核对的检查点：

- `Type` 精确为 `ALIYUN::NAS::ProtocolService`；五个必填字段显式声明，不因默认值而省略 `ProtocolType` 与 `ProtocolSpec`。
- `FileSystemId` 的 `Ref` 指向已声明的无默认值 String 参数，或同栈 `ALIYUN::NAS::FileSystem` 的 `FileSystemId` 返回值；`VpcId`、`VSwitchId` 来自已声明的参数或合法同栈引用，环境相关 ID 不写死在模板里。
- `VpcId` 引用与文件系统 VPC 的来源保持一致；云端实际一致性、交换机归属、文件系统存在性与协议服务状态只能部署或查询后确认，离线阶段不宣称已验证。
- 如声明 `Throughput`，确认它是 Integer 且按 MB/s 理解；如声明 `Description`，静态核对长度、开头字符及 `http://`、`https://` 前缀限制。
- 每个 `Fn::GetAtt` 的第一项指向已声明的协议服务逻辑 ID，第二项仅为 `ProtocolServiceId`（协议机集群 ID）或 `FileSystemId`（回显所属文件系统）；不要输出 `MountTargetDomain`、`FsetId` 等其他资源的属性。
- 若资源或输出带 `Condition`，两者使用相同条件，避免条件不成立时引用未创建的资源。

## 易错边界

- 把 `ProtocolService` 当作文件系统或挂载点替代品：它不创建存储本体，也不返回 `MountTargetDomain`。
- 只看到默认值就省略必填的 `ProtocolType` 或 `ProtocolSpec`；默认值不改变必填事实。
- `VpcId` 与目标 CPFS 文件系统 VPC 不一致，或 `VSwitchId` 与所选 VPC 来自不同网络；这类取值错误通常只能在部署阶段暴露，传入前由调用方核对。
- 试图通过栈更新调整 `VpcId`、`VSwitchId`、`FileSystemId`、`ProtocolType`、`ProtocolSpec` 或 `Throughput`；官方标记这些字段不可更新。
- 把 `Throughput` 当作 Mbps 等其他带宽单位，或在未核实可购规格时写入任意数值。
- `Description` 长度不在 2~128 个字符内、未以字母或中文开头，或以 `http://`、`https://` 开头。
- 从协议服务读取官方返回值之外的属性，或把 `ProtocolServiceId` 当作文件系统 ID、文件集 ID 或挂载点域名使用。
- 把资源部署成功等同于 NFS 客户端已挂载成功；网络可达性、客户端软件与授权状态须另行确认。

## 官方依据

- [ALIYUN::NAS::ProtocolService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice)
- [ALIYUN::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem)
- [ALIYUN::NAS::Fileset](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)
- [DATASOURCE::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)
- [文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)
