# IP 白名单管理

返回产品入口：[邮件推送（DirectMail）](knowledge://clouds/aliyun/products/directmail/directmail.md)。本页覆盖 `ALIYUN::DirectMail::Ipfilter`（IP 白名单条目）的操作决策、依赖与易错边界。

## 何时采用

IP 保护用于限制允许发信的来源 IP，对 SMTP 与 API 发信生效；开启后，发信 IP 必须包含在白名单内，否则发信会被限制（[官方指南](https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection)）。需要固定发信出口、防止账号被冒用发信时采用。

两件容易混淆的事：

- 添加白名单条目：`ALIYUN::DirectMail::Ipfilter` 做的事，一个资源对应一条条目。
- 开启 IP 防护开关：另一项设置，在控制台“邮件设置 > IP 防护”勾选开启；资源定义不含防护开关属性，创建条目不代表防护已开启。

## 操作顺序与配额

1. 先把全部发信 IP 加入白名单，再开启 IP 防护，保证正在执行的发信任务成功率；发信 IP 变化时尽快更新白名单，否则发信失败（[官方指南](https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection)）。
2. 白名单最多支持 10 条，每条为一个 IP、IP 区间或 IP 段（控制台每行一条）；规划条目数量与合并网段时留意该上限。
3. 不要填写内网 IP（如 `192.168.0.0-192.168.255.255`、`172.16.0.0-172.31.255.255`、`10.0.0.0-10.255.255.255`）；白名单针对公网发信出口 IP。

## 资源：ALIYUN::DirectMail::Ipfilter

添加一条 IP 白名单条目，把调用方提供的 IP 加入白名单（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-ipfilter#concept-c95b6af)）。

- 唯一必填输入为 `IpAddress`（String），官方描述为“IP地址、IP区间或IP段”。三种格式的常见示例（仅示意格式，完整定义以官方 schema 与[官方指南](https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection)为准）：单 IP `220.181.12.241`、连字符区间 `220.181.12.241-220.181.12.255`、CIDR 网段 `220.181.12.0/24`。可写字面量或 `Ref` 引用已声明的 String 参数。
- 官方属性表标注 `IpAddress` 不允许更新；更换白名单 IP 不能就地修改，应按新建条目并移除旧条目规划。
- 官方定义为单条条目，未给出逗号分隔多值写法；需要多条时按条目分别声明资源，不要臆造多值格式。
- 可独立声明：官方 schema 未给出对 `ALIYUN::DirectMail::Domain` 的必填依赖或关联属性，不要凭字段名推断它需要 `DomainId` 或域名资源输出；与域名资源同栈编排时按业务要求组织，依赖关系以官方 schema 为准。

最短局部片段（资源条目，逻辑 ID、参数名按实际要求替换）：

```json
"<白名单条目逻辑ID>": {
  "Type": "ALIYUN::DirectMail::Ipfilter",
  "Properties": { "IpAddress": { "Ref": "<IP参数名>" } }
}
```

## 返回值（仅 3 项）

`Fn::GetAtt` 可用属性仅 3 项，与域名类资源的 18 项共用列表（见[发信域名创建、查询与验证](knowledge://clouds/aliyun/products/directmail/domain-setup.md)）不同，不得混用：

- `IpfilterId`：IP 条目对应的 ID，常用于模板输出，如 `{"Fn::GetAtt": ["<条目逻辑ID>", "IpfilterId"]}`。逐字拼写为 `IpfilterId`，不是 `IpFilterId`。
- `IpAddress`：该条目的白名单 IP。
- `CreateTime`：创建时间。

## 易错边界

- 把 `IpfilterId` 误拼为 `IpFilterId` 等变体；对条目取 `DomainId` 等域名类返回值，或使用 3 项之外的属性。
- 以为创建条目即已启用 IP 保护；或启用时白名单未加全发信 IP，导致正常发信失败。
- 填写内网 IP，臆造逗号分隔多值写法，或以为 `IpAddress` 可原地更新。
- 推断本资源必须引用域名资源。

## 官方依据

- `ALIYUN::DirectMail::Ipfilter`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-ipfilter#concept-c95b6af
- IP 保护启用与条目限制：https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection
