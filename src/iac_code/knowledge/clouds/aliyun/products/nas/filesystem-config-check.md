# 既有文件系统的配置核实与刷新策略

返回产品入口：[文件存储 NAS](knowledge://clouds/aliyun/products/nas/nas.md)。本页适用于 `DATASOURCE::NAS::FileSystem` 的只读查询；创建、挂载与权限约束见入口页。

## 何时采用

- 文件系统已由控制台、其他栈或历史部署创建，本栈只需读取其当前配置：排查挂载协议不符（NFS 与 SMB 客户端选错）、核对加密配置、确认付费类型与到期时间，或把实际配置传给下游资源与输出。
- 该数据源只读查询，不创建、不修改、不修复文件系统，也不接管其生命周期；查询前提是目标文件系统已存在。不要用 `ALIYUN::NAS::FileSystem` 来“核实”既有对象——那是创建资源，会新建文件系统，两者输入与返回属性也不相同。
- 只需传递文件系统 ID 时直接 `Ref` 参数即可，不必声明查询；文件系统在同一个模板中创建时，直接引用创建资源返回的 `FileSystemId`。

## 输入与绑定核对

- 唯一必填输入是 `FileSystemId`（String，允许更新）：待查询的既有文件系统 ID，改这个值就是改查询对象。既有对象按入口页规则用无默认值参数并以 `Ref` 绑定；同栈创建的文件系统用 `Fn::GetAtt` 引用创建资源的 `FileSystemId`，形成先创建后查询的依赖。
- `RefreshOptions`（String，可选，允许更新）：取 `Always` 或 `Never`，默认 `Never`。
- 数据源只接受上述两个输入。不要把创建资源的输入（如 `ProtocolType`、`StorageType`、`Capacity`、`EncryptType`）当作查询条件传入；这些是查询的返回结果，误把另一资源的输入套到数据源上会导致校验或部署失败。
- 外部输入参数保持最小声明：绑定 `FileSystemId` 的参数只需 `Type: String` 且无默认值；除非调用方明确要求，不要给参数附加 `Description` 等元数据字段——当调用方限定仅使用指定字段时，多余的参数元数据即违背该字段约束。注意区分：数据源返回清单里的 `Description` 是查询输出属性，与参数声明中的同名元数据字段无关。
- 出现输入参数报错时逐项核对：调用方明确指定的绑定与引用目标、参数逻辑 ID 与 `Ref` 目标一致、参数无默认值且类型为 String、传入的确实是文件系统 ID，而不是控制开关参数、挂载点域名（`MountTargetDomain`）或权限组名（`AccessGroupName`）等其他资源的输入；修正绑定后同步核对下游引用。

## 栈更新时的刷新策略

- `Never`（默认）：资源栈更新时从不重新查询，结果停留在首次读取的配置；文件系统此后在栈外发生变化（如付费方式、到期时间）时，模板里的属性仍是旧值。
- `Always`：每次栈更新都重新读取当前配置。排查或整改依赖最新配置时显式设置：

```json
"RefreshOptions": "Always"
```

- 仅在只需一次性快照、明确不关心后续变化时才保留默认 `Never`。不要假设栈更新会自动刷新查询结果；依据旧缓存的 `ProtocolType` 或 `EncryptType` 排查，会选错挂载协议客户端或误判加密与续费整改方向。

## 按排查目标选返回属性

输出经 `Fn::GetAtt` 读取，属性名逐字取自官方返回清单；不要用 `Ref` 引用数据源自身，也不要用输入参数回显代替返回值。读取文件系统 ID 写作 `{"Fn::GetAtt": ["<数据源逻辑 ID>", "FileSystemId"]}`。

- 挂载协议不符：读 `ProtocolType` 确定 NFS/SMB，再匹配客户端与挂载参数；`StorageType`、`FileSystemType`、`Capacity`、`Bandwidth` 与 `MeteredSize`（低频介质存储用量）核对性能与容量口径。
- 加密疑问：读 `EncryptType` 与 `KmsKeyId`，确认是否加密及所用 KMS 密钥。
- 位置与就近访问：读 `ZoneId`，核对文件系统所在可用区与客户端位置。
- 付费与续费：读 `PaymentType` 与 `ExpiredTime`，判断续费整改方向。注意命名差异：数据源返回 `PaymentType`，创建资源 `ALIYUN::NAS::FileSystem` 的付费输入是 `ChargeType`，两套字段不可互换引用，也不要把创建入参当作查询返回值。

完整返回清单（含 `Description`、`CreateTime`、`Ldap`、`Tags` 等）以官方资源定义为准。

## 易错边界

- `FileSystemId` 双重身份：`Properties.FileSystemId` 是查询入参，`Fn::GetAtt` 的 `FileSystemId` 是查询输出，二者不可混淆。
- 官方返回清单不含 `ChargeType`、`Status`、`RegionId` 等名称；不要凭创建入参、API/SDK 字段或记忆臆造输出名，清单外名称或错误大小写会导致校验失败。
- 默认 `Never` 不随栈更新刷新；依赖最新配置的排查必须显式 `Always`。
- 查询成功只说明配置事实，不代表可挂载：挂载失败仍按入口页核对挂载点网络可达、协议客户端与权限规则；查询也不会修正协议、加密或续费状态，整改是另行操作。

## 官方资料

- `DATASOURCE::NAS::FileSystem`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem
- `ALIYUN::NAS::FileSystem`（创建输入对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
