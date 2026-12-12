# 查询既有 NAS 文件系统信息

本页覆盖 `DATASOURCE::NAS::FileSystem` 在复用场景下的适用条件、查询输入、刷新策略与输出引用，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。新建文件系统与挂载网络见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)，客户端授权见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 何时采用

- 文件系统已存在、生命周期不由 ROS 接管，而挂载规划、条件核对或栈输出需要它的存储类型、协议类型、所在可用区、加密类型、容量、文件系统类型与付费类型等属性时，声明 `DATASOURCE::NAS::FileSystem` 按传入的 `FileSystemId` 查询。它只读取信息，不创建、不修改、不删除文件系统，删除栈也不删除被查询的文件系统。
- 只拿到 ID、缺少属性信息时，用查询结果替代对协议、规格或加密状态的猜测，不要凭 ID 前缀推断这些取值。
- 需要新存储本体或由 ROS 接管生命周期时用 `ALIYUN::NAS::FileSystem`；创建前查询目标地域可用区支持用 `DATASOURCE::NAS::Zones`。三者用途不同，不能互相替代。
- 同栈创建 `ALIYUN::NAS::FileSystem` 时，依赖衔接直接取其返回的 `FileSystemId`（该资源可引用输出仅 `FileSystemId`）；需要读取存储类型等其余属性时，把该 ID 传给本数据源查询。
- 只需传入 ID 补建挂载点、权限规则或文件集、不消费其他属性时，无默认值 String 参数传 ID 即可，不必声明数据源。

## 查询输入与刷新决策

- `FileSystemId`：String，必填，允许更新，指向目标地域内既有文件系统，通常经无默认值 String 参数由调用方传入。栈更新时改传新 ID 即改查另一文件系统，下游引用与条件需随之重新核对；离线只能核对引用表达式，不能验证该 ID 在云端是否存在（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)）。
- `RefreshOptions`：String，可选，允许更新，有效值仅 `Never` 与 `Always`，决定资源栈更新时数据源的刷新策略：
  - `Never`（默认，省略即此值）：更新栈时不刷新数据源，沿用已读取的属性；属性在栈外被修改时，栈内引用不会随之变化。适合属性只作一次性基线或回显、带外变更不影响本栈结论的场景。
  - `Always`：更新栈时始终重新查询。挂载规划、条件核对或栈输出必须反映文件系统当前状态（如栈外扩容、调整付费类型或标签变更后）时显式选它，否则更新栈后拿到的仍是上次查询的旧值。
- 刷新策略只决定栈更新时是否重查，不会修改文件系统本身；首次创建栈时数据源照常查询。把 `Never` 理解为“自动同步栈外变更”是常见误解。

## 返回属性与引用方式

一律用 `Fn::GetAtt` 读取，形如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "<属性名>"]}`，栈输出用同一表达式。官方返回值按用途分组（完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)）：

- 挂载与客户端规划：`ProtocolType`（协议类型，决定客户端用 NFS/SMB 等哪种方式接入）、`StorageType`（存储类型/性能层级）、`FileSystemType`（文件系统类型）、`ZoneId`（所在可用区，用于核对交换机与客户端的可用区亲和）、`Capacity`（容量）、`Bandwidth`（带宽）。
- 安全核对：`EncryptType`（加密类型）、`KmsKeyId`（KMS 密钥 ID）。
- 费用与生命周期：`PaymentType`（付费类型）、`CreateTime`（创建时间）、`ExpiredTime`（到期时间）、`MeteredSize`（低频介质存储用量）。
- 标识与元数据：`FileSystemId`（回显所查 ID）、`Description`（描述）、`Tags`（标签信息集合）、`Ldap`（LDAP 配置信息集合）。`Tags` 与 `Ldap` 是集合，不是单个字符串。

返回值反映被查询文件系统的实际状态，本页分组不是校验白名单，也不是可购规格枚举；属性单位与取值枚举不在本页推断，创建约束以 [ALIYUN::NAS::FileSystem schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem) 为准。

## 局部片段与核对点

参数与查询资源（局部片段，非完整模板；逻辑 ID 与参数名按各自模板约定替换，`RefreshOptions` 按上文决策取舍）：

```json
"ExistingFileSystemId": { "Type": "String" }
```

```json
"ExistingFs": {
  "Type": "DATASOURCE::NAS::FileSystem",
  "Properties": {
    "FileSystemId": { "Ref": "ExistingFileSystemId" },
    "RefreshOptions": "Always"
  }
}
```

栈输出经 `Fn::GetAtt` 引用返回属性：

```json
"ExistingProtocol": { "Value": { "Fn::GetAtt": ["ExistingFs", "ProtocolType"] } },
"ExistingZone": { "Value": { "Fn::GetAtt": ["ExistingFs", "ZoneId"] } }
```

离线可核对的检查点：

- `Properties.FileSystemId` 的 `Ref` 指向已声明的 String 参数或同栈文件系统的 `FileSystemId` 返回值，不写死环境相关 ID；无默认值参数由调用方在部署时提供。
- `RefreshOptions` 若显式写入，取 `Never` 或 `Always`；省略即默认 `Never`，需要最新属性时确认为 `Always`。
- 每个 `Fn::GetAtt` 的第一项是已声明的数据源逻辑 ID，第二项在官方返回值列表内；拼写或大小写不符的属性名在部署阶段才暴露。
- 数据源按条件启用时，引用其返回值的输出声明相同条件，避免条件不成立时引用未创建的资源。

部署后输出检查点：回显的 `FileSystemId` 与传入 ID 一致；`ProtocolType`、`ZoneId`、`EncryptType`、`Capacity` 等与挂载规划预期一致，不一致说明查询对象或环境假设错误，应先修正再继续。实际属性值只能在部署成功后取得，离线阶段不能验证云端文件系统状态。

## 与其他资源的衔接

- 查询到的 `FileSystemId` 可供同栈 `ALIYUN::NAS::MountTarget` 或 `ALIYUN::NAS::Fileset` 经 `Fn::GetAtt` 引用，替代直接引用参数；两种写法都以该 ID 真实存在为前提。
- 数据源不产生挂载入口：客户端访问仍要 `MountTarget` 与权限组，挂载域名取 `MountTarget` 的 `MountTargetDomain`，不是数据源属性；网络与授权决策见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)与[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 易错边界

- 把数据源当创建资源：输入只有 `FileSystemId` 与 `RefreshOptions`，不能声明 `ProtocolType`、`StorageType` 等创建属性，也不接管生命周期。
- 混淆返回属性：`ALIYUN::NAS::FileSystem` 只返回 `FileSystemId`；存储类型、协议、可用区等要经本数据源取得，不能从创建资源的返回值里取。
- 以为更新栈会自动重查：默认 `Never` 不刷新，据旧容量或旧付费类型做判断会出错。
- `Fn::GetAtt` 引用官方返回值列表之外的属性名、指向未声明的逻辑 ID，或把 `Tags`、`Ldap` 集合当单个字符串输出。
- 把查询成功等同于客户端可挂载：数据源只反映文件系统元数据，网络可达、授权与挂载状态另行确认。

## 官方依据

- [DATASOURCE::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)
- [ALIYUN::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem)
