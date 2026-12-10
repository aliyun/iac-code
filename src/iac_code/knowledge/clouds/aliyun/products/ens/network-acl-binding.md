# 绑定网络 ACL 到 ENS 网络

返回产品入口：[边缘节点服务 ENS](knowledge://clouds/aliyun/products/ens/ens.md)。字段完整定义见 [ALIYUN::ENS::NetworkAclAssociation 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkaclassociation)，官方用途为「绑定网络 ACL 至网络」。

## 何时采用

调用方已持有网络 ACL 与 ENS 网络，只需建立两者之间的绑定、统一施加访问控制。该资源只创建关联，不创建 ACL、网络或实例；需要新建实例见[创建 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-creation.md)。

## 依赖什么

- 上游是已存在的网络 ACL 与 ENS 网络。复用模板外资源时 ID 由已声明参数或字面量提供。
- 同栈新建网络侧资源（字段以官方 schema 为准）：
  - `ALIYUN::ENS::Network` 创建专有网络：必填 `CidrBlock`、`EnsRegionId`，输出 `NetworkId`；网段取 `10.0.0.0/8`（默认）、`172.16.0.0/12`、`192.168.0.0/16` 或其子集，两属性均不允许更新（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-network)）。
  - `ALIYUN::ENS::NetworkAcl` 创建网络 ACL：无必填属性，规则在可选的 `AclEntries` 中配置，最多 40 条规则，每条含 `Direction`（`ingress` / `egress`）、`Policy`（`accept` / `drop`）、`CidrBlock`、`Protocol`（`ALL` / `TCP` / `UDP` / `ICMP` / `GRE`）、`PortRange`（如 `1/120`、`80/80`，端口 1–65535；`-1/-1` 表示不限制端口，仅 ICMP、GRE、ALL 协议可用）、`Priority`（1–100，默认 1）等；输出 `NetworkAclId`。`AclEntries` 允许更新，`NetworkAclName`、`Description` 不允许（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkacl)）。
  - 交换机用 `ALIYUN::ENS::VSwitch`，必填字段与网段约束见[创建 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-creation.md)的「网络接入与私网 IP」。
- 用 `Fn::GetAtt` 取上述输出即可建立依赖；网络 ID 不是实例 ID，`InstanceId` 不能充当 `NetworkIds` 的列表项。

## 会改变写法的输入约束

- `NetworkAclId`（string，必填）：待关联 ACL 的 ID，由 `String` 参数或字面量传入。
- `NetworkIds`（list，必填）：官方约束最多 30 个网络，GetResourceType 摘要的长度约束为 `Min: 1`、`Max: 30`，空数组不合法。用 `Json` 参数整体 `Ref` 传入 JSON 数组，或直接写数组字面量；不要拆成逗号分隔字符串或单个字符串。引用其他资源输出的单个网络 ID 时也要放进数组再传入。元素级 schema（取值格式、是否允许重复）未展开，需要时查 `GetResourceType`。
- 两属性在官方属性表中「允许更新」均为否：改动绑定目标或范围不能预期原地更新，需按资源替换评估对既有绑定的影响。
- `NoEcho`、`AssociationProperty` 等是 `Parameters` 下对应参数定义内的元数据，不是本资源属性，只按调用方明确指定的字段和值填写。

## 可引用输出

只有 `NetworkAclId`（它同时是必填输入）。`NetworkIds` 只是输入属性，不能用 `Fn::GetAtt` 取回绑定列表；也不要按实例或数据源的输出清单推断本类型输出。`Ref` 本资源的返回值未被官方摘要覆盖，需要当作值使用时先查目标 schema，不要假定返回 `NetworkAclId`。

## 条件化绑定（最短局部片段）

按环境开关条件化绑定时，资源与引用其输出的输出项挂同一 `Condition`，条件不成立时一起跳过；`Fn::Equals` 操作数顺序与条件写法见[查询已有 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-query.md)的「按开关决定是否查询」。选择参数与两个输入参数须分别声明，不得把环境选择参数同时当作绑定输入；不需要开关时省略 `Condition`。占位符局部示例（非完整模板）：

```json
"<关联资源逻辑ID>": {
  "Type": "ALIYUN::ENS::NetworkAclAssociation",
  "Condition": "<条件名>",
  "Properties": {
    "NetworkAclId": {"Ref": "<ACL ID String参数>"},
    "NetworkIds": {"Ref": "<网络ID列表Json参数>"}
  }
}
```

输出取值用 `{"Fn::GetAtt": ["<关联资源逻辑ID>", "NetworkAclId"]}`。

## 容易踩的坑

- 把 `NetworkIds` 写成 String、逗号拼接字符串或单个网络 ID；传空数组或一次超过 30 个网络。
- 期望 `Fn::GetAtt` 返回 `NetworkIds`，或套用实例、数据源的输出清单。
- 以为该资源会顺带创建 ACL 或网络本体；用实例 ID 充当网络 ID。
- 以为改 `NetworkIds` 能原地更新绑定。
