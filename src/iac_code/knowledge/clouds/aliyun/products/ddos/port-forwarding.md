# 端口转发规则接入

## 何时采用

- 业务已经确定要经 Anti-DDoS Pro / Anti-DDoS Premium 实例做四层端口转发，并把流量回源到指定源站 IP 时，声明 `ALIYUN::DDoSPro::Port`。
- 该资源只描述一条转发规则，不购买、不创建高防实例，也不替代 DDoS 原生防护或产品规格选型。
- 需要不改网络架构、仅提升云产品自身基础防御时，先评估 DDoS 原生防护，而不是本资源。
- 需要 HTTP/HTTPS 等七层接入时，本资源不适用，应转向对应产品能力并核对官方文档。

## 依赖与数据准备

- **高防实例**：`InstanceId`（String，必填）是转发规则所属 Anti-DDoS Pro / Anti-DDoS Premium 实例的 ID。实例必须在规则创建前已经存在，或由已核实的同栈实例资源先创建。复用已有实例时，实例 ID 通常经模板参数传入；同栈创建时，先核实实例资源类型、属性与可作为 `InstanceId` 的输出。
- **前端协议**：`FrontendProtocol`（String，必填）只支持 `tcp`、`udp`，不要从产品名称推断其他协议。
- **源站列表**：`RealServers`（List，必填）是源站 IP 地址数组，长度为 0–20。经参数传入时，常用 `Type: Json` 的模板参数承载列表，并通过 `Ref` 传给 `RealServers`；不要把多个地址压缩成单个字符串或用逗号拼接代替列表。
- **端口**：`FrontendPort` 与 `BackendPort` 均为可选 String，取值范围为 0–65535。分别表示对外转发端口与源站端口；只有需求明确时才填写。

字段与实时校验规则以 [ALIYUN::DDoSPro::Port 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port) 为准。

## 配置判断

- 复用已有实例和同栈创建实例是两种路径：前者只准备实例 ID；后者必须先确认实例资源及其可引用输出。没有官方依据时，不要把 `ALIYUN::DDoSPro::Port` 写成实例创建资源。
- 只填写业务明确需要的属性。`FrontendPort`、`BackendPort` 是可选字段，不要为了“补全”而添加。
- 已核实 `Fn::GetAtt` 输出仅 `FrontendPort`。需要其他输出时，先查官方资源定义，不要使用未核实属性。
- 本资源的更新、替换行为未在当前资料中核实。变更规则前应查看官方资源文档或实时 schema，并结合业务流量影响评估，不应假定属性一定支持原地更新。
- Port 与 `ALIYUN::DDoS::Policy` 之间没有已核实的属性级 ID 传递。若业务要求策略与特定实例或端口关联，先查官方 schema 确认承载字段。

## 容易踩什么坑

- `FrontendPort`、`BackendPort` 的 schema 类型是 String；即使值在数字语义上有效，也应按字符串形式传递。
- `RealServers` 是列表属性，不是逗号分隔字符串；长度超过 20 不满足已核实约束。
- `InstanceId` 指向的实例不存在、不可用或权限不足时，规则无法按预期创建；这类问题属于实例或账号前置条件，不要用修改端口字段规避。
- 不要凭字段名或产品名推断支持七层协议、实例创建或策略绑定能力。

## 官方依据

`ALIYUN::DDoSPro::Port` 的属性、协议、端口范围、源站列表与输出：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port>。
