# RDS SQL Server AD 域配置与变更排查

`ALIYUN::RDS::ADInfo` 由资源栈为 RDS SQL Server 实例配置 Active Directory 域信息（接入自建 AD 域），不是只读查询；只读取实例信息改用 `DATASOURCE::RDS::DBInstance`，见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。 [ADInfo 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 先查当前域配置

用 [DescribeADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-describeadinfo-sqlserver) 传入 `DBInstanceId`、`RegionId`，核对 `ADStatus`、`ADDNS`、`ADServerIpAddress`、`UserName` 和 `AbnormalReason`。实例数据源和 `ADInfo` 输出均无法还原完整域配置。未接入时按首次配置操作，已入域时先核对变更路径。

## 首次接入

- 核对实例版本和接入条件。仅支持通用型或独享型、包年包月或按量付费实例，须由阿里云主账号配置。通过自建域创建的 System Admin 或主机账号类账号权限超出 RDS 控制范围，官方说明此类实例无法保证 SLA。[ModifyADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-modifyadinfo-sqlserver)
- 域控可位于 ECS、其他云平台或本地 IDC，须与实例双向可达。ROS 的 `ADServerIpAddress` 还要求同 VPC。跨网络时先核实控制台或 API 接入方式。[域控、DNS、权限与端口要求](knowledge://clouds/aliyun/products/rds/ad-domain.md)
- 在 `Resources` 下声明 `ALIYUN::RDS::ADInfo`，`Properties` 中五项属性均为必填 `String`。`DBInstanceId` 引用同栈 `ALIYUN::RDS::DBInstance` 或数据源返回的实例 ID，`ADDNS` 填域名，`ADServerIpAddress` 填域控 IP，`ADAccountName` 和 `ADPassword` 填域账号和密码。
- 按调用方约定绑定各自参数，流程开关仅用于 `Conditions`。域密码参数省略 `Default` 并设 `NoEcho: true`，输出与日志不得回显密码。以下为 `Parameters` 片段。

```json
{"ADDomainPassword": {"Type": "String", "NoEcho": true}}
```

`Fn::GetAtt` 第一项为资源逻辑 ID，第二项只能是 `DBInstanceId` 或 `ADDNS`。条件启用时输出和下游资源须与资源处于同一有效分支。

## 既有配置变更

1. 五项属性均不支持原地更新，包括只换域账号或轮换密码。先核实域侧凭据变更、实例同步和栈变更影响。替换、重建或停机行为须另行确认。
2. 用 [ModifyADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-modifyadinfo-sqlserver) 修改域信息，用 [DeleteADSetting](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-deleteadsetting-sqlserver) 退出所在域。两者均须传 `DBInstanceId` 和 `RegionId`。`ModifyADInfo` 的域名、域控 IP、域账号和密码为可选。
3. 换域时先退出原域，再加入新域。迁移域控或修改域名前，先按当前状态确认是否须退域。加入或退出 AD 域都需要重启 Windows 操作系统，安排在业务低峰期并预留中断窗口。[RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)
4. 操作完成后再用 `DescribeADInfo` 核对域名、域控 IP、账号、状态与异常原因，确认生效后再继续下游配置。

## 故障排查

- **模板校验失败**。核对类型、五项输入、参数类型、`Ref` 与 `Fn::GetAtt`。`ADAccountName` 和 `ADPassword` 使用域凭据，`ALIYUN::RDS::Account` 使用数据库凭据。`ADDNS` 填域名，`ConnectionString` 为数据库连接串。
- **入域失败或网络异常**。先查 `ADStatus` 和 `AbnormalReason`，再核对域账号权限、DNS 和网络。`InstanceNetworkType`、`VpcId`、`VSwitchId` 从[实例数据源](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)读取，域控侧另查其网络配置。
- **取值无效**。`InvalidAdUserName`、`InvalidAdIp`、`InvalidAdDomain` 分别检查域账号、域控 IP、域名。
- **操作顺序错误**。`InvalidOperation.Add` 时检查是否已入域，`InvalidOperation.Remove` 或 `DeleteADSetting` 的 `InvalidOperation.Invalid` 时检查实例是否仍在域中。修复后重查状态再决定是否重试。
