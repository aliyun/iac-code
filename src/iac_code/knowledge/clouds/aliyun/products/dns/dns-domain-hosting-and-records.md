# 域名接入与解析记录配置

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `ALIYUN::DNS::Domain` 与 `ALIYUN::DNS::DomainRecord`：前者把域名新增到云解析 DNS 托管，后者在已托管域名下创建一条解析记录。两者都不完成注册商处的 NS 委派，也不购买付费实例。

## 何时采用

- **新域名接入**：域名尚未托管在云解析 DNS 时使用 `ALIYUN::DNS::Domain`。已托管域名不要重复声明，直接通过输入把域名传给记录资源。
- **添加解析记录**：域名已托管，或同栈由 `ALIYUN::DNS::Domain` 创建时，使用 `ALIYUN::DNS::DomainRecord`。一个逻辑资源对应一条记录；多条记录声明多个资源。
- **同栈接入再添加记录**：记录的 `DomainName` 用 `Fn::GetAtt` 取域名资源的 `DomainName` 输出，避免调用方重复输入同一域名。
- **只需查询存量域名**：改用 `DATASOURCE::DNS::Domains`。数据源不能让域名出现；需要普通解析记录时也不必声明 `ALIYUN::DNS::Instance`。
- **只需查询或核对存量解析记录**：改用 `DATASOURCE::DNS::DomainRecords`。它只读返回记录 ID 与记录明细，不创建记录；搜索模式与输出引用见[解析记录列表查询](knowledge://clouds/aliyun/products/dns/dns-domain-records-query.md)。

## 域名托管与 NS 委派

- `ALIYUN::DNS::Domain` 的 `DomainName` 必填且不允许原地更新；已经托管的域名不要重复声明该资源。
- `GroupId`、`ResourceGroupId`、`Tags`（最多 20 个）只改变分组、资源组与标签归属，不改变解析语义；是否写入由业务要求决定。
- 可引用输出包括 `DomainId`、`DomainName`、`GroupId`、`GroupName`、`PunyCode`（仅中文域名返回）、`DnsServers` 与 `Arn`。
- `DnsServers` 是在域名注册商处修改 NS 委派的依据。委派属于模板外操作；域名资源创建成功不代表委派完成或解析已生效。

依据：[ALIYUN::DNS::Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domain)。

## 解析记录配置决策

- 必填核心属性是 `DomainName`、`RR`、`Type`、`Value`。`DomainName` 是托管域名本身，不含主机记录部分；主机记录写在 `RR`。解析 `@.example.com` 时，`DomainName` 为 `example.com`、`RR` 为 `@`；解析 `www.example.com` 时，`RR` 为 `www`。
- `Type` 常见示例包括 A、CNAME、TXT、MX；完整类型与值格式以[官方解析记录说明](https://help.aliyun.com/zh/dns/pubz-add-parsing-record)和资源 schema 为准，不要把常见示例当作完整枚举或校验白名单。
- `Value` 必须与 `Type` 配套。CNAME 的值是目标域名，不是带协议或路径的 URL；TXT 保留业务给出的原始字符，不要擅自增删引号、等号、空格或转义。
- MX 记录需要 `Priority`，范围为 1–10，数值越小优先级越高；其他常见记录类型不要为了补默认值而添加该字段。
- `TTL` 单位为秒，ROS schema 范围为 1–86400，默认 600；实际可用下限受域名绑定套餐影响，例如免费版/个人版最小 600 秒，企业标准版最小 60 秒，企业旗舰版最小 1 秒。需要特定 TTL 时显式写入，完整版本差异见[TTL 定义](https://help.aliyun.com/zh/dns/ttl-definition)。
- `Line` 表示解析线路，默认值为 `default`；需要指定线路时按产品线路定义选择，不主动补齐默认值。
- 按已核对 schema，`DomainName` 不允许更新；`RR`、`Type`、`Value`、`TTL`、`Line`、`Priority` 允许更新。变更前确认目标 ROS 版本的实时 schema 与业务影响。
- 可引用输出为 `RecordId`，用于标识本资源创建的记录；不能用输入域名替代记录 ID。

依据：[ALIYUN::DNS::DomainRecord](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainrecord)。

## 控制台参数校验

域名输入参数可在 `Parameters` 下对应参数定义内设置 `AssociationProperty: ALIYUN::DNS::Domain::ValidateDomain`，用于控制台校验 DNS 域名可用性；`AssociationPropertyMetadata` 支持 `RegionId` 与 `DomainType`。这两个字段与参数 `Type` 同级，不属于 `Resources`。该校验只辅助控制台输入，不替代域名所有权、账号库存或权限检查。

依据：[DNS 资源与关联属性](https://help.aliyun.com/zh/ros/dns-resources)。

## 易错边界

- 把“已有域名添加记录”误写成 `ALIYUN::DNS::Domain` 会尝试重复托管；把“只查询存量域名”误写成托管资源会创建新资源。
- 同一 `RR` 与解析线路下可能存在既有冲突记录；CNAME 与其他类型并存前应核对业务是否允许，不要仅凭模板语法判断唯一性。
- 模板校验通过不能证明域名已购买、NS 已切换、套餐允许目标 TTL、同名记录不存在或解析已在公网生效。
- 记录类型约束只适用于本次涉及的记录；既有其他记录不因本次新增记录的类型选择而需要改动。
