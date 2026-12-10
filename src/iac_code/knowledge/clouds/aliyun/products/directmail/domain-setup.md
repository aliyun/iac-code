# 配置并验证发信域名

回到产品入口：[邮件推送（DirectMail）](knowledge://clouds/aliyun/products/directmail/directmail.md)。

## 何时采用

需要用新域名发信，或希望在同一资源栈里创建域名并把域名 ID、验证状态传给后续资源与输出时，使用 `ALIYUN::DirectMail::Domain`。域名已经存在时改用数据源读取，见[复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。

## 依赖与前提

- 账号配额：每个阿里云账号最多 5 个发信域名；一个主域名及其所有子域名只能被一个账号占用；已用于企业邮箱或其他邮件推送的域名不可复用，建议改用子域名（[域名配置相关问题](https://www.alibabacloud.com/help/zh/direct-mail/domain-name-configuration-faqs/)）。
- 域名形态：`DomainName` 必填，长度 1–50，仅数字、大小写字母、`.`、`-`；产品侧暂不支持中文域名。填 `example.com` 属于主域名，填 `mail.example.com` 属于子域名，两者在解析配置上有差异（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378)、[如何配置发信域名](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)）。其他部署模式的条件必选项须按该资源官方定义核对后再写入，不凭印象添加属性。
- DNS 管理权限：解析记录要在域名所属的 DNS 服务商处添加，域名资源本身不写 DNS 记录。控制台的“自动配置解析”要求域名购于阿里云且与邮件推送同账号、未用于其他邮箱/邮件推送场景，并且只有华东支持；不满足时只能手动配置。
- 最小写法：`"Properties": {"DomainName": {"Ref": "<域名参数名>"}}`；后续引用用 `{"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}`。

## 创建之后必须做的解析与验证

1. 取得应配置的记录值：资源返回值中 `SpfRecord`、`MxRecord`、`TracefRecord` 是控制台提供的 SPF、MX、CNAME 记录值，`CnameRecord` 是 CNAME 主机记录的自定义部分；所有权 TXT 记录值以控制台域名配置清单为准。
2. 在 DNS 服务商处逐条添加解析。SPF 记录只能有一条，多个出口 IP 需合并进同一条 SPF；`ip4:` 不要写成 `ipv4:`。
3. 等待解析生效后触发验证：一般 4 小时内生效，最迟 48 小时，具体以域名服务商文档为准；长期未通过可再次手动验证。
4. 判定口径：新域名需 SPF、DKIM、DMARC、MX 四项全部通过；老域名按所有权、SPF、MX 三项通过即可。DKIM 公钥需提交工单申请，通常 1–3 个工作日提供（[如何配置发信域名](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)、[域名配置相关问题](https://www.alibabacloud.com/help/zh/direct-mail/domain-name-configuration-faqs/)）。

## 用返回值判断状态，而不是猜

`ALIYUN::DirectMail::Domain` 与 `DATASOURCE::DirectMail::Domain` 的可用输出属性一致，共 18 项：`CnameAuthStatus`、`CnameConfirmStatus`、`CnameRecord`、`CreateTime`、`DefaultDomain`、`DnsMx`、`DnsSpf`、`DnsTxt`、`DomainId`、`DomainName`、`DomainType`、`IcpStatus`、`MxAuthStatus`、`MxRecord`、`SpfAuthStatus`、`SpfRecord`、`TlDomainName`、`TracefRecord`（官方拼写为 `TracefRecord`）。按用途分组理解：

- 应配置值：`SpfRecord`、`MxRecord`、`TracefRecord`、`CnameRecord`。
- 公网已解析到的值：`DnsSpf`、`DnsMx`、`DnsTxt`（所有权记录）。把它们与应配置值对比，可定位解析未生效或填错记录。
- 验证与身份标志：`SpfAuthStatus`、`MxAuthStatus`、`CnameAuthStatus`、`CnameConfirmStatus`（是否改动过 CNAME 主机记录）、`IcpStatus`（备案状态）、`DefaultDomain`（是否默认域名）、`TlDomainName`（主域名）。
- 标识与时间：`DomainId`、`DomainName`、`CreateTime`。

`Fn::GetAtt` 的属性名必须落在上述列表内；`DomainType` 等字段的完整语义以官方资源定义为准，不据字面推断取值。

## 易错边界

- 域名创建成功就当作可发信：解析与验证未完成时发信会受影响，验证状态要看输出而不是资源创建结果。
- 把 `DnsSpf`、`DnsMx` 当成“应该配置的记录值”写进 DNS，方向正好相反。
- 期望改 `DomainName` 原地生效：该属性允许更新为“否”，变更走替换；而已成功创建发信地址的域名不可删除，替换前必须评估影响。
- 验证通过后修改或删除 DNS 记录，可能导致收件服务器拒收；不再使用时应删除域名并清理相关解析。
- 用企业邮箱域名或中文域名做发信域名，会影响企业邮箱收发或直接不被支持。
