# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL 和 MariaDB，容灾、备份恢复、监控与弹性伸缩由平台负责。ROS 可创建实例、账号、数据库、授权与 AD 域配置，也可只读引用既有实例。按场景读对应小节，细节在同目录专题按需打开。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 新建实例与规格、存储、IO 选型

`ALIYUN::RDS::DBInstance` 创建实例，生命周期由资源栈管理；复用既有实例改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（GB）、`SecurityIPList`（IP 白名单）；MariaDB 须 `VSwitchId`。完整属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

扩容或升配先分清瓶颈：容量不足才按可售范围与步长扩存储；容量已够、仅 IOPS 不足时先核实目标组合是否支持高性能云盘弹性 IO（文档称「IO 性能突发」）——支持且接受 IOPS 上限自动升降则优先评估弹性 IO（存储不变），不支持或不接受自动调整再按可售组合评估存储类型或规格升配，不要一遇 IO 触顶就扩存储或升更高 PL。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

瓶颈分支判断以本节为准；需核实具体组合的弹性 IO 支持明细、可售范围或变配步长，或查引擎/系列（`Category`）选择、条件必选项与容量估算时再读 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)，以查询结果和购买页为准。负载波动或间歇的 Serverless 取舍与空闲成本见 [实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)；白名单格式、访问面与备份基线见 [网络访问面、备份与性能基线](knowledge://clouds/aliyun/products/rds/network-backup-performance.md)。

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 只读查询已存在的实例，声明在 `Resources` 下（ROS 无 `DataSources` 段），不创建、修改或释放，不接管生命周期。官方定义无必填输入，`DBInstanceId`、`RefreshOptions` 均为可选 `String`：定位确定实例时显式传 `DBInstanceId`，不要为「补齐必填」加入创建型属性。查询结果用 `Fn::GetAtt` 读取，`DBInstanceId`（实例 ID）是该类型已核实的官方返回属性，可直接引用；不用 `Ref`、输入参数或资源逻辑 ID 顶替。按条件启用数据源时，消费其 `Fn::GetAtt` 返回值的输出与下游资源须处于同一有效分支，跳过查询的分支不能保留指向未启用数据源的输出；条件名与操作数由调用方给出。只读查询与创建型的返回集合不同，其余返回属性见 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

只需查询并输出实例属性（含按条件启用查询与输出）时本节已够；查询成功后的状态判定、刷新语义、磁盘单位换算、下游绑定示例或引用失败排查见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。迁移后处置源实例（释放或退订前的保护、计费与灾备核对）见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 账户类型与权限

`ALIYUN::RDS::Account` 的 `AccountType` 影响授权选型：默认 `Normal` 普通账号须用 `ALIYUN::RDS::AccountPrivilege` 逐库授权；`Super` 高权限账号是否免授权按引擎与建库顺序核实，不默认跨引擎套用。随实例创建的主账号类型是 `ALIYUN::RDS::DBInstance` 的 `MasterUserType`，不要与 `AccountType` 混用。同栈新建库与账号时依赖写在哪个资源、指向谁，既有绑定如何核实，以及按引擎选权限，见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [DBInstance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## 数据库账号与库

`ALIYUN::RDS::Account` 在实例上创建数据库账号，依赖 `DBInstanceId`，账号名与密码由调用方参数传入，勿在输出暴露密码。`ALIYUN::RDS::Database` 在实例下创建数据库，依赖实例 ID，按引擎选 `CharacterSetName`。两者可绑定既有实例（数据源返回的 `DBInstanceId`）或同栈实例。同栈授权时的 Database 依赖要求见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 由资源栈为实例配置 Active Directory 域信息，非只读查询。必填字符串 `DBInstanceId`、`ADAccountName`（域账号）、`ADDNS`（域名）、`ADPassword`（域密码）、`ADServerIpAddress`（域控 IP）；域控须与实例同 VPC，实例规格、计费方式与操作账号另有接入前提。返回值仅 `ADDNS`、`DBInstanceId`（实例 ID），用 `Fn::GetAtt` 读取，不用 `Ref`、输入参数或资源逻辑 ID 顶替；域密码参数设 `NoEcho: true`。

- 首次配置：核对上述必填项与接入前提后，由本资源栈完成域信息配置。
- 既有配置变更：官方定义这五项输入「允许更新」均为否，迁移域控、改域名、更换目标实例、换域账号或轮换域密码任一项，都不能把修改模板输入当作原地更新；须先核实当前域配置与 SQL Server 官方域变更路径，不推断替换、重建或停机。

首次/既有变更判定、接入前提与故障排查见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 通过 ROS 为数据库账号授权

`ALIYUN::RDS::AccountPrivilege` 为普通账号逐库授权。同栈同时新建 `ALIYUN::RDS::Database` 与 `ALIYUN::RDS::Account` 并授权时，须在 Database 资源的 `DependsOn` 中指定对应 Account 资源；授权资源引用账号与库不能替代该依赖。绑定既有库或账号先核实已存在且与授权目标一致，不照搬同栈依赖；仅声明授权资源时不触发该约定，不新增依赖或虚构创建资源。权限值按目标实例引擎选择，PostgreSQL 还须核对存储形态。必填绑定、参数声明、多库配对、变更边界与排查见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)
