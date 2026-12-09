# 创建加速域名

返回主入口：[内容分发网络 CDN](knowledge://clouds/aliyun/products/cdn/cdn.md)。本页整理用 `ALIYUN::CDN::Domain` 把域名接入 CDN、由栈管理加速配置时会改变设计与排查结论的判断；完整属性定义以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain#concept-y23-vk3-fhb) 为准。必填属性为 `CdnType` 与 `DomainName`，其余属性按下列判断按需写入。

## 按内容形态选择业务类型（CdnType）

`CdnType` 必填，只能取官方枚举，按加速内容形态选择，不能填枚举外的字符串或自定义业务名：

- `web`：图片与小文件加速。
- `download`：大文件下载分发。
- `video`：音视频点播加速。
- `liveStream`：合法取值之一；业务适用说明在已核实资料中未展开，选用前以官方文档确认适用场景。

业务类型不明确时向调用方确认，不要猜测；用户明确指定的类型按其要求写入。

## 域名形态与白名单条件（DomainName、TopLevelDomain）

- `DomainName` 必填，为对外提供加速的域名；支持以 `.` 开头的泛域名（官方示例 `.a.com`），按需要覆盖的子域范围选择泛域名或精确域名。
- `TopLevelDomain` 可选，为顶级域名，仅白名单用户可配置；未确认白名单资格时不要主动填写。

## 决定加速区域（Scope）

- 已核实取值：`domestic`（服务端默认，仅中国内地加速）、`overseas`（全球加速，不含中国内地）。
- 其余取值未核实（已核实资料仅见以 `g` 开头的残片）；需要中国内地与全球兼覆盖等场景时，先用 ROS `GetResourceType` 或官方文档核实完整枚举，不得猜测填值。
- 面向海外用户时必须显式改选区域，沿用默认会导致海外用户无法就近加速。用户未要求时不写 `Scope`；明确指定 `domestic` 等默认值时仍显式写入。

## 配置回源：Sources 与 OriginServers

源站决定 CDN 未命中缓存时回哪里取内容，有两个入口：

- 两者功能相同，都声明回源地址列表；**同时配置时 `OriginServers` 优先**。只保留一种回源声明，避免两处配置不一致；排查回源异常时先确认实际生效的入口。
- 类型不同：`Sources` 为 string，`OriginServers` 为 list 且最多 20 项（Length.Max=20）；不得互相套用结构。
- `Sources` 的字符串格式与 `OriginServers` 的列表项字段在已核实资料中未展开，写入前按官方 schema 或 `GetResourceType` 核实，不得凭 API/SDK 参数推断 ROS 嵌套层级。

需要回源健康检查时，按用户给定地址配置 `CheckUrl`（健康检查 URL）。

## 资源组与标签（ResourceGroupId、Tags）

- `ResourceGroupId` 可选，资源组 ID；留空时系统自动填入默认资源组 ID，仅在用户要求归属特定资源组时写入。该属性不在本资源 `Fn::GetAtt` 返回值中，需要输出资源组时走数据源，见[查询与复用加速域名](knowledge://clouds/aliyun/products/cdn/cdn-domain-query.md)。
- `Tags` 可选，创建时最多 20 个（Length.Max=20）；每项含 `Key`（必填）与 `Value` 两个属性，完整路径 `Properties.Tags[].Key`、`Properties.Tags[].Value`。

## 创建后可取出的值与跨资源传值

`Fn::GetAtt` 返回属性仅 `Arn`、`Cname`、`DomainName`，不含 `ResourceGroupId`、`CdnType`、`Scope`、`Sources`、`Tags` 等；需要这些配置信息时配套 `DATASOURCE::CDN::Domain` 查询，取值来源见查询专题。已核实资料未给出本资源 `Ref` 的返回值；跨资源传递域名时用 `Fn::GetAtt` 取 `DomainName`，需要 `Ref` 语义时先查官方文档确认。

最短局部片段（占位符，非完整模板；可选属性按上文决策补充，参数由调用方提供）：

```json
"<域名逻辑ID>": {
  "Type": "ALIYUN::CDN::Domain",
  "Properties": {
    "CdnType": { "Ref": "<业务类型参数名>" },
    "DomainName": { "Ref": "<域名参数名>" }
  }
}
```
