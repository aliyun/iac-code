# 管理发信 IP 防护白名单

回到产品入口：[邮件推送（DirectMail）](knowledge://clouds/aliyun/products/directmail/directmail.md)。

## 何时采用

通过 SMTP 或 API 发信、出口 IP 可枚举，且希望阻止他人冒用账号发信时，用 IP 防护白名单限制来源 IP。`ALIYUN::DirectMail::Ipfilter` 维护单条白名单条目，`DATASOURCE::DirectMail::Ipfilters` 查询账号下已有条目。

## 能力边界：条目不等于开关

开启或关闭 IP 防护是独立动作：在控制台“邮件设置 > IP 防护”勾选，或调用 `UpdateIpProtection` 接口（开关状态可用 `GetIpProtection` 查询）；白名单资源只负责条目本身，没有开关属性（[开启 IP 防护](https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection)、[IP 防护相关接口](https://help.aliyun.com/zh/direct-mail/ip-protection)）。

顺序会直接影响发信成功率：首次使用先把发信 IP 加入白名单，再开启防护；防护开启后，发信 IP 不在白名单中就会被限制发信，出口 IP 变更必须及时更新白名单。

## 创建条目：ALIYUN::DirectMail::Ipfilter

- 必填 `IpAddress`，官方定义为白名单 IP，支持三种形态（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-ipfilter#concept-c95b6af)、[开启 IP 防护](https://help.aliyun.com/zh/direct-mail/user-guide/enable-ip-protection)）：单 IP 如 `220.181.12.241`；IP 区间如 `220.181.12.241-220.181.12.255`；IP 段如 `220.181.12.0/24`。这些是官方常见示例，精确校验规则以资源定义为准。
- 不要填内网地址（如 `192.168.*`、`172.16–31.*`、`10.*` 网段）；白名单最多 10 条，出口 IP 多时优先用区间或网段合并，而不是逐条堆叠。
- 最小写法：`"Properties": {"IpAddress": {"Ref": "<IP参数名>"}}`；输出用 `{"Fn::GetAtt": ["<条目资源逻辑ID>", "IpfilterId"]}`。
- 可用输出共 3 项：`IpfilterId`（条目 ID，官方拼写不是 `IpFilterId`）、`IpAddress`、`CreateTime`。不要套用域名资源的返回值。
- `IpAddress` 允许更新为“否”：换 IP 走替换而不是原地修改。结合“防护开启后白名单外 IP 被限制”，替换窗口可能造成发信失败，变更时先加新条目再清理旧条目更稳妥。
- 该资源可独立声明，资源定义未给出对 `ALIYUN::DirectMail::Domain` 的必填依赖或关联属性；组合编排时不要臆造域名引用字段。其他部署模式的条件必选项须按官方定义核对后再写入。

## 查询条目：DATASOURCE::DirectMail::Ipfilters

- 资源定义只给出可选 `RefreshOptions`（`Always`、`Never`，默认 `Never`），没有必填输入；不需要任何属性时 `Properties` 可为空对象 `{}`。它不创建条目，账号下需已有条目（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-ipfilters#concept-8fe85d8)）。
- 输出只有 `IpfilterIds`（条目 ID 列表）与 `Ipfilters`（条目详情列表）。官方资源页已给出 `Ipfilters` 列表项字段为 `IpfilterId`、`IpAddress`、`CreateTime`，与创建资源返回值同名但层级不同，取值按官方定义的完整属性路径书写。
- 需要按 IP、条目 ID 等条件筛选时，先查官方定义确认筛选属性，再按要求写入；不要用创建资源字段或 API 参数推断。
- 核对链路：`IpfilterIds` 的元素与 `ALIYUN::DirectMail::Ipfilter` 的 `IpfilterId` 是同一标识，可用于确认新建条目是否已进入账号白名单；这是字段层面的对应，不代表云端结果已验证。
- 栈更新时若希望读到最新白名单，显式写 `RefreshOptions: Always`；默认 `Never` 不刷新查询结果。刷新策略的写入条件见[复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。

## 易错边界

- 以为声明白名单条目就开启了防护，或开启防护后漏加新的发信出口 IP，导致发信被限制。
- 填入内网 IP、超过 10 条上限，或把 IP 区间/网段写成产品未定义的形式。
- 拼写混用：`IpfilterId` 与 `IpfilterIds` 分属创建资源与列表数据源，`IpFilterId` 之类变体不存在；也不得对 `DATASOURCE::DirectMail::Domains` 取 `IpfilterIds`，两个列表数据源输出互不通用；逻辑 ID、参数名相同不代表资源类型可互换。
- 期望改 `IpAddress` 原地更新，或在防护已开启时直接替换唯一白名单条目。
