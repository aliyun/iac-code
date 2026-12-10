# 账号、数据库与授权

返回主入口：[云原生数据库 PolarDB](knowledge://clouds/aliyun/products/polardb/polardb.md)。

## 何时采用

业务需要可登录的数据库账号与库时，在集群（新建或已有）上叠加 `ALIYUN::POLARDB::Account` 与 `ALIYUN::POLARDB::Database`。两者都经 `Properties.DBClusterId` 归属集群：同栈创建时引用集群资源，复用已有集群时 `Ref` 集群 ID 参数（见[新建或复用集群](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）。

## 账号：ALIYUN::POLARDB::Account

字段完整定义见[官方资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-account)。

- `AccountName` 为账号名；`AccountPassword` 为口令，通过设置 `NoEcho: true` 的参数传入，避免回显与明文记录，且不得写入 `Outputs`。
- `AccountType` 按权限要求选择：默认值为 `Super`（高权限），普通账号用 `Normal`。不需要高权限时应显式写 `Normal`，不要依赖默认值隐式授予高权限。
- 本资源没有可用于 `Fn::GetAtt` 的返回属性，不要对其取属性。

## 数据库与授权：ALIYUN::POLARDB::Database

字段完整定义见[官方资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-database)。

- `DBClusterId`、`DBName`、`CharacterSetName` 必填；字符集取值查官方 Schema。
- 对账号的授权由本资源的 `AccountName`、`AccountPrivilege` 表达，不是独立资源；`ReadOnly`、`ReadWrite` 为常见权限示例，其余取值查官方 Schema，不要把示例当完整枚举。授权对象应为 `Normal` 账号。
- **同栈授权顺序**：`Database` 授权与 `Account` 使用同一用户名参数时，`Database` 必须通过 `DependsOn` 依赖该 `Account`，使授权等待账号创建完成。
- 本资源同样没有可用于 `Fn::GetAtt` 的返回属性。

## 易错边界与排查

- 对 `Account` / `Database` 使用 `Fn::GetAtt` 是非法引用；需要输出账号名或库名时引用对应参数或字面值。
- 授权失败先查账号是否已创建（`DependsOn`）、账号是否 `Normal`、权限取值是否在官方定义内。
- 建有账号不等于可连接：仍需网络可达、集群 `SecurityIPList` 放行客户端网段、账号与数据库权限正确；连接失败按此链路排查。公网地址本身不授予数据库访问权限。
- 口令出现在 `Outputs`、或账号默认拿到 `Super` 权限，都是应在模板评审中拦下的问题。
