# 邮件推送（DirectMail）

邮件推送（Direct Mail）用于发送事务邮件、通知邮件和批量邮件。发信域名是 SMTP 会话中 Mail-From 的后缀，收件方按它统计发信频率与信誉，因此每个账号必须先有发信域名才能发信（[产品简介](https://help.aliyun.com/zh/direct-mail/)、[如何配置发信域名](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)）。ROS 侧可编排的是发信域名、发信 IP 防护白名单条目及其查询数据源；发信地址、邮件模板、实际发信、IP 防护开关与配额调整不在这些资源内，走控制台或产品 API。

## 核心选型

- **新建域名还是复用存量域名**：域名尚未登记时用 `ALIYUN::DirectMail::Domain` 创建；域名已在控制台或其他资源栈创建时，用数据源读取，不要重复创建同名域名。单个已知域名用 `DATASOURCE::DirectMail::Domain`，需要盘点账号下全部域名时用 `DATASOURCE::DirectMail::Domains`。
- **创建成功不等于可以发信**：域名资源只完成登记，还须在域名 DNS 侧添加所有权、SPF、MX 等记录并验证通过；新域名要求 SPF、DKIM、DMARC、MX 全部通过。把域名投入发信前先看验证状态输出，流程见[配置并验证发信域名](knowledge://clouds/aliyun/products/directmail/domain-setup.md)。
- **是否启用发信 IP 防护**：出口 IP 固定且要防止他人冒用 SMTP/API 发信时，维护 IP 白名单条目并开启防护；防护开启后白名单外的 IP 会被限制发信。条目维护与开启动作是两件事，见[管理发信 IP 防护白名单](knowledge://clouds/aliyun/products/directmail/ip-protection.md)。

## 会改变设计的关键约束

- 每个阿里云账号最多创建 5 个发信域名；一个主域名及其全部子域名只能被一个阿里云账号用作发信域名；已用于企业邮箱或其他邮件推送服务的域名不能再复用，官方建议用子域名（[域名配置相关问题](https://www.alibabacloud.com/help/zh/direct-mail/domain-name-configuration-faqs/)）。
- `DomainName` 长度 1–50，只能包含数字、大小写字母、`.`、`-`；产品侧暂不支持中文等非英文/拼音域名（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378)、[域名配置文档](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)）。
- `DomainName` 与 `IpAddress` 在资源定义中均为“允许更新：否”，改域名或改 IP 会走资源替换而不是原地修改；已成功创建发信地址的域名不可删除，域名验证成功后 DNS 记录也不能修改或删除。变更前先评估替换与解绑代价。
- IP 白名单最多 10 条，只接受公网单 IP、IP 区间或 IP 段，禁止内网地址；首次使用应先加白名单再开启防护（[开启 IP 防护](https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection)）。
- 列表数据源（`DATASOURCE::DirectMail::Domains`、`DATASOURCE::DirectMail::Ipfilters`）的 `RefreshOptions` 取值 `Always`、`Never`，默认 `Never`，`Never` 时资源栈更新不刷新查询结果。单查 `DATASOURCE::DirectMail::Domain` 的取值与默认值尚未完全核实，写入前先用 `GetResourceType` 核对，见[复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。只在需要控制刷新行为时显式写入该属性。
- 按开关参数条件化创建或查询时，受控资源的相关输出应带同一 `Condition`：条件不成立时资源不创建（数据源不执行查询），输出因带同一条件一并跳过，避免引用不存在的资源。条件与函数的通用写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 资源用途与依赖

- `ALIYUN::DirectMail::Domain`：新建发信域名，唯一必填输入是 `DomainName`，不依赖其他 DirectMail 资源。前提是域名可被本账号占用且 DNS 可管理；创建后仍要完成解析与验证，返回值提供应配置的记录值与验证状态。操作与边界见[配置并验证发信域名](knowledge://clouds/aliyun/products/directmail/domain-setup.md)。
- `DATASOURCE::DirectMail::Domain`：按 `DomainId`（必填，不是 `DomainName`）查询一个已存在域名的详情，本身不创建域名。同栈创建时用 `Fn::GetAtt` 取域名资源的 `DomainId`，同时形成先创建后查询的隐式依赖；栈外已有域名由参数传入 ID。见[复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。
- `DATASOURCE::DirectMail::Domains`：查询账号下发信域名列表，无必填输入，仅有可选 `RefreshOptions`；适合复用存量域名或做盘点。输出是 `DomainIds`、`Domains` 两个列表，不能套用单查资源的返回值。见[复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。
- `ALIYUN::DirectMail::Ipfilter`：新增一条发信 IP 白名单条目，必填 `IpAddress`。可独立声明，资源定义未给出对域名资源的必填依赖；它只维护条目，不负责开启防护。见[管理发信 IP 防护白名单](knowledge://clouds/aliyun/products/directmail/ip-protection.md)。
- `DATASOURCE::DirectMail::Ipfilters`：查询已有白名单条目列表，无必填输入，仅有可选 `RefreshOptions`；输出 `IpfilterIds`、`Ipfilters` 两个列表，其 ID 元素与创建资源的 `IpfilterId` 对应。见[管理发信 IP 防护白名单](knowledge://clouds/aliyun/products/directmail/ip-protection.md)。

## 易错边界

- 把数据源当创建资源使用，或让 `DomainId` 指向尚未创建的域名。
- 混用单查与列表的输出：单查/创建资源用 `DomainId`，列表数据源用 `DomainIds`；白名单同理区分 `IpfilterId` 与 `IpfilterIds`。两个列表数据源查询对象不同，`Type` 按对象逐字选择，输出互不通用；逻辑 ID、参数名相同也不代表资源类型可互换。
- 期望改 `DomainName`、`IpAddress` 能原地更新，或以为创建白名单条目就等于开启了 IP 防护。
- 未覆盖的属性、取值范围与列表项结构，查询对应资源的官方定义或 ROS `GetResourceType` 后再写入，不按 API/SDK 参数推断 ROS 字段。

通用 ROS 语法（`Ref`/`Fn::GetAtt` 合法目标、`Conditions` 条件部署、参数元数据）见共享页面 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
