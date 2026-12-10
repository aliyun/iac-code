# 发信域名创建、查询与验证

返回产品入口：[邮件推送（DirectMail）](knowledge://clouds/aliyun/products/directmail/directmail.md)。本页覆盖 `ALIYUN::DirectMail::Domain`（创建）与 `DATASOURCE::DirectMail::Domain`（查询）的操作决策、资源依赖与易错边界。

## 何时新建、何时复用

- 同栈新建：声明 `ALIYUN::DirectMail::Domain` 登记新发信域名。只需输出新建域名属性（如 `DomainId`）时，直接对域名资源 `Fn::GetAtt`，不必额外加数据源。
- 复用已有域名：声明 `DATASOURCE::DirectMail::Domain`，`DomainId` 由调用方经参数传入（如 `{"Ref": "<域名ID参数名>"}`）；数据源只查询，不创建域名，部署前目标域名必须已存在。
- 新建后再查询：数据源 `DomainId` 用 `{"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}`，既取值又建立隐式依赖（先创建域名，再执行查询）。

## 创建发信域名（ALIYUN::DirectMail::Domain）

schema 确认的唯一必填输入为 `DomainName`（String）：长度 1–50，可包含数字、大写字母、小写字母、`.`、`-`；官方属性表标注不允许更新，更换发信域名不能就地修改该属性，应按新建域名资源规划。其他字段先查[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378)（或 ROS `GetResourceType`）确认后再写入，不凭印象添加。

产品侧配额与占用限制（[创建域名限制](https://help.aliyun.com/zh/direct-mail/what-are-the-restrictions-on-setting-up-domain-names)、[如何配置发信域名](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)）：

- 每个账户可创建 5 个发信域名；官方建议用 2 个不同域名区分触发邮件与批量邮件。
- 暂不支持除英文或拼音外的其他文字域名，如中文域名。
- 已用于其他企业邮箱或邮件推送产品的域名不能再用于本产品；不可使用企业邮箱域名（可能导致其收信异常），可用其子域名。建议使用二级域名，避免外发信誉问题影响一级域名。
- 一个主域名及其所有子域名只能被一个阿里云账号用作发信域名；其他账号不能再使用该主域名或其任意子域名。
- 已成功创建发信地址的域名不可删除；未添加过发信地址的域名可以删除。

最短局部片段（资源条目，逻辑 ID、参数名按实际要求替换）：

```json
"<域名资源逻辑ID>": {
  "Type": "ALIYUN::DirectMail::Domain",
  "Properties": { "DomainName": { "Ref": "<域名参数名>" } }
}
```

## DNS 配置与验证判断

ROS 登记域名只是建立记录，不代表归属校验通过、解析生效或可发信。按[官方配置流程](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)操作：

1. 在域名解析服务商处，按控制台“新建域名”给出的清单逐条添加记录。常见示例（仅示意格式，实际记录值以控制台清单或资源返回属性为准，不要照抄文档示例）：所有权 TXT（主机名 `aliyundm`）、SPF TXT（如 `v=spf1 include:spf1.dm.aliyun.com -all`）、MX（如 `mx01.dm.aliyun.com`）。SPF 记录只能有一条，多个出口 IP 须合并到一条。
2. 配置后回到控制台触发“验证”；长时间未验证通过时，建议再次手动点击验证按钮。解析生效一般在 4 小时内、最迟 48 小时，具体以域名服务商为准。
3. 判定标准：新域名需 SPF、DKIM、DMARC、MX 四项全部验证通过；老域名按所有权、SPF、MX 三项验证通过即可。

## 返回值（两类域名资源共用）

`ALIYUN::DirectMail::Domain` 与 `DATASOURCE::DirectMail::Domain` 的 `Fn::GetAtt` 可用属性一致，共 18 项（官方拼写即 `TracefRecord`），按用途分组（含义依据官方资源页与数据源页）：

- 待配置的记录值（邮件推送控制台提供）：`SpfRecord`（SPF 记录值）、`MxRecord`（MX 记录值）、`TracefRecord`（CNAME 记录值）、`CnameRecord`（CNAME 主机记录自定义部分）。
- 公网域名解析到的实际值：`DnsSpf`、`DnsMx`、`DnsTxt`（所有权记录值）。与控制台提供值比对，可排查解析未生效或配置错误。
- 验证与状态标志：`SpfAuthStatus`、`MxAuthStatus`、`CnameAuthStatus`（验证标志）、`CnameConfirmStatus`（是否改动了 CNAME 主机记录）、`IcpStatus`（备案状态）。
- 基础信息：`DomainId`（域名 ID，常用于输出或作为数据源输入）、`DomainName`、`CreateTime`、`DefaultDomain`（是否为默认域名）、`TlDomainName`（主域名）、`DomainType`。`DomainType` 的含义在资源页写作“邮件推送控制台提供的所有权记录”、数据源页写作“域类型”，两处描述不一致，使用前以目标资源的 `GetResourceType` schema 或控制台为准，不推断。

排查“解析未生效/校验未通过”时，对比控制台提供的记录值与同类公网解析值，再看对应校验状态；按需把相关属性经 `Fn::GetAtt` 输出，属性名须逐项落在上述 18 项内。返回值未覆盖 DKIM、DMARC 等全部校验项，完整清单与各项含义以控制台和官方文档为准，不要凭字段名推断不存在的属性。`ALIYUN::DirectMail::Ipfilter` 不适用本列表，见[IP 白名单管理](knowledge://clouds/aliyun/products/directmail/ip-whitelist.md)。

## 查询已有域名（DATASOURCE::DirectMail::Domain）

- 必填 `DomainId`（String）：必须指向已存在的域名；误用 `DomainName` 或指向尚未创建的域名都会出错。两种取值接线见上文“何时新建、何时复用”。
- 可选 `RefreshOptions`：资源栈更新时数据源的刷新策略，允许值 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源，`Always` 的完整刷新语义以[官方数据源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)为准。仅在需要控制更新时的刷新行为时显式写入，不主动补默认值。
- 返回值与上文 18 项一致。

最短局部片段（查询同栈新建的域名）：

```json
"<数据源逻辑ID>": {
  "Type": "DATASOURCE::DirectMail::Domain",
  "Properties": { "DomainId": { "Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"] } }
}
```

## 易错边界

- 把数据源当创建资源使用；用 `DomainName` 作查询输入；`DomainId` 指向尚未创建的域名。
- 把“资源创建成功”当成“验证通过、可发信”，忽略验证标志与 DNS 生效时间。
- 把 `TracefRecord` 误拼为 `TraceRecord`；`Fn::GetAtt` 属性超出上述 18 项列表。
- 把域名类返回值列表套用到 `ALIYUN::DirectMail::Ipfilter`（后者仅 3 项）。
- 选用已被其他账号或邮箱产品占用的域名，或计划删除已创建发信地址的域名；试图就地更新 `DomainName`。

## 官方依据

- `ALIYUN::DirectMail::Domain`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378
- `DATASOURCE::DirectMail::Domain`：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain
- 域名配置与验证流程：https://help.aliyun.com/zh/direct-mail/user-guide/configurations/
- 创建域名限制：https://help.aliyun.com/zh/direct-mail/what-are-the-restrictions-on-setting-up-domain-names
