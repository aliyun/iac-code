# 域名接入与回源配置

产品入口见[全站加速 DCDN](knowledge://clouds/aliyun/products/dcdn/dcdn.md)。本页说明 `ALIYUN::DCDN::Domain` 的接入前提、域名格式、回源地址结构与主备回源决策；属性定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)为准，加速区域与标签等可选能力见[加速区域与可选能力](knowledge://clouds/aliyun/products/dcdn/acceleration-scope.md)。

## 接入前提

按[添加加速域名接口文档](https://help.aliyun.com/zh/edge-security-acceleration/dcdn/developer-reference/api-dcdn-2018-01-15-adddcdndomain)，接入前需已开通 DCDN 服务，加速域名必须已成功备案；首次把一个新域名接入 DCDN 还需完成域名归属权验证（`VerifyDcdnDomainOwner`，DNS 解析或文件验证），验证通过后再次添加该域名或其子域名无需重复验证（见[验证域名归属权](https://help.aliyun.com/zh/edge-security-acceleration/dcdn/getting-started/verify-domain-name-ownership)）。这些前提不满足时，先补备案与验证，再编排资源栈。

## 确定加速域名

- `DomainName` 必填，String，通常经 String 参数以 `Ref` 传入；一个资源仅支持添加单个域名，多个域名分别声明资源。
- 支持以 `.` 开头的泛域名，官方示例 `.a.com`；其他泛域名写法未经官方确认，使用前核对官方文档。

## 配置回源地址

`Sources` 必填，List，最多 20 项。每项是一个对象，官方资源定义的字段为 `Type`、`Content`、`Priority`、`Port`、`Weight`：

- 源站类型与地址：`Type` 与 `Content` 必填。`Type` 取值 `ipaddr`（IP 源站）、`domain`（域名源站）或 `oss`（OSS Bucket 为源站），枚举见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)与[添加加速域名接口文档](https://help.aliyun.com/zh/edge-security-acceleration/dcdn/developer-reference/api-dcdn-2018-01-15-adddcdndomain)。`ipaddr`/`domain` 的 `Content` 填源站 IP 地址或域名；`oss` 填 Bucket 的公网访问域名（公网 Endpoint），不支持 OSS 内网域名作为源站，见[配置源站](https://help.aliyun.com/zh/edge-security-acceleration/dcdn/user-guide/configure-an-origin-server)。源站是已有服务时按其对外 IP 或域名填写。
- 主备与权重：`Priority` 取值 20~30，默认 20（20 为主源，30 为次源）；官方要求配置多个源站时指定优先级，因此多源场景显式写出主备关系。`Weight` 为回源权重，取值 100 以内，默认 10。
- 回源端口：`Port` 为 Integer，默认 80，可设 443 或自定义端口号，需与源站实际监听端口一致，否则回源不通。
- 字段级疑问（新增字段、取值边界）仍以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)或 `GetResourceType` 为准，核对顺序见[配置核对与故障回退](knowledge://clouds/aliyun/products/dcdn/verification-and-fallback.md)；DCDN OpenAPI/SDK 的回源参数结构与 ROS 层级不保证一致，不得拼凑，无法确认时在交付说明中标注，不虚构取值。

## 复用已有源站还是同栈创建

- 复用已有源站：直接把现有 IP 或域名写入 `Content`。
- 同栈创建源站：在列表项中用 `Ref` / `Fn::GetAtt` 引用同栈资源的地址类输出，让回源地址随资源联动，避免手写地址漂移。
- 整体传参：可整体经 `Type: Json` 参数以 `{"Ref": "<Json 参数名>"}` 传入，内容必须是符合上述结构的合法 JSON 数组；参数由调用方提供时不设默认值。局部写法：

```json
"Sources": { "Ref": "<源站Json参数名>" }
```

- 源站信息可能含敏感内容，对应参数设 `NoEcho: true` 避免回显。
- 健康检查：可选 `CheckUrl`（String）指定源站健康检查 URL；需要探测源站可用性时配置，调用方未要求时不必补写。

## 易错边界

- `Sources` 超过 20 项、列表项缺少 `Type` 或 `Content`，或 Json 参数内容不是合法数组。
- 把 `Type` 写成 `ip`、`fc_domain` 等取值：DCDN 官方确认的源站类型仅 `ipaddr`、`domain`、`oss`；`fc_domain` 是 CDN（`ALIYUN::CDN::Domain`）的源站类型（见[CDN 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain)），不要跨产品照搬枚举。
- 一个资源里写入多个加速域名；泛域名未采用官方确认的 `.` 开头格式。
- 多源站未显式指定 `Priority`，主备关系不明确。
- 域名未备案或未完成归属权验证就接入，创建会失败；先满足接入前提。
- 入栈后直接在模板里修改 `Sources` 并执行栈更新：回源地址列表及其列表项字段均不允许更新，可能失败或触发替换；先按[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dcdn/config-migration.md)核实更新行为与迁移保护做法。
