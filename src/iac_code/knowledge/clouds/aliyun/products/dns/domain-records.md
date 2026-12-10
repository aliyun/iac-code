# 添加与修改解析记录（ALIYUN::DNS::DomainRecord）

返回产品入口：[云解析 DNS](knowledge://clouds/aliyun/products/dns/dns.md)。

`ALIYUN::DNS::DomainRecord` 为已托管域名添加一条解析记录（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainrecord)）。

## 何时采用与资源粒度

- 只需要把域名指向 IP、别名或文本校验值等静态结果时用本资源；需要按地址健康状态切换流量时走 GTM 健康检查，见[地址池健康检查](knowledge://clouds/aliyun/products/dns/monitor-config.md)。
- 一条逻辑资源对应一条解析记录；多条记录声明多个逻辑资源，并分别绑定各自的输出。
- 记录依附已托管域名：`DomainName` 确定域名，`RR` 是相对主机记录，二者共同构成完整解析域名，根域的主机记录填 `@`。域名未托管时先处理托管，见[域名托管与复用](knowledge://clouds/aliyun/products/dns/domain-hosting.md)。

## 复用已有托管域还是同栈创建

- 已托管：`DomainName` 用 `Type: String` 参数传入并以 `Ref` 引用，不重复创建托管域、注册域名或购买 DNS 套餐。
- 同栈托管：记录与托管域使用同一域名值（可共用同一个参数）；托管域没有可引用的域名输出时，用 `DependsOn` 保证先托管后加记录，不要虚构 `Fn::GetAtt` 目标。

## 必填属性与类型条件

- 必填 `DomainName`、`RR`、`Type`、`Value`，都是 `Properties` 的直接字段，无嵌套配置对象；不要凭 API/SDK 参数名推断 ROS 层级。
- `Type` 决定 `Value` 的格式，常见示例有 `A`、`CNAME`、`TXT`、`MX`；完整类型清单与各类型的值格式以官方资源定义中的解析记录类型说明为准，不要把示例当校验白名单。
- `CNAME`：`Value` 必须是目标域名，不能是带协议或路径的 URL；避免与同一 `RR` 下其他类型记录冲突。
- `TXT`：`Value` 原样保留业务提供的文本，等号、空格等实际字符不做改写、转义、增删或包裹。
- `MX`：用 `Priority` 设置邮件服务器优先级，数值越小优先级越高，其他记录类型不需要该属性；`Priority` 的条件必填性与取值范围以官方资源定义为准。

## 可选属性与修改边界

- `TTL`：整数秒，常见默认 600 秒（10 分钟）；允许范围受 DNS 套餐限制，按官方 TTL 说明与所用套餐核对，用户明确指定时按指定值写入。
- `Line`：解析线路，默认线路取 `default`；完整线路枚举以官方资源定义为准。
- `TTL`、`Line`、`Priority` 仅在用户要求或场景需要时显式设置，不主动补齐默认值；该限制只针对资源属性，不适用于参数的控制台元数据（见域名托管专题）。
- 修改已有模板时只改目标记录，保持其他记录的字段与输出绑定不变。改动 `DomainName`、`Type`、`Value` 前核对官方定义的「允许更新」列，确认是原地更新还是替换资源；替换会改变记录 ID，应按新增记录处理并核对下游引用。

## 输出与生效核对

- 用 `Fn::GetAtt` 取 `RecordId`（解析记录 ID）核对所创建的记录，不能用输入域名或 `RR` 替代。
- 记录创建成功不代表解析已传播生效；除权威 NS 委派（见域名托管专题）外，记录侧还要求同一 `RR` 下无冲突记录、TTL 在所用套餐允许范围内。

最短局部片段（占位符，非完整模板）：

```json
{
  "<逻辑ID>": {
    "Type": "ALIYUN::DNS::DomainRecord",
    "Properties": {
      "DomainName": { "Ref": "<域名参数>" },
      "RR": "@",
      "Type": "<记录类型>",
      "Value": "<记录值或参数引用>"
    }
  }
}
```

输出绑定最短片段：`{ "Fn::GetAtt": ["<记录逻辑ID>", "RecordId"] }`。
