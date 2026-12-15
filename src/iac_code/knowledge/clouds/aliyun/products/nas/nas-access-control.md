# NAS 访问权限（权限组与规则）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `ALIYUN::NAS::AccessGroup` 与 `ALIYUN::NAS::AccessRule` 的字段约束、引用关系与易错边界。适用于给已有或新建文件系统配置客户端访问授权。

## 何时采用

- 已有文件系统与网络，只需新增或收紧客户端访问。
- 新建完整链路时，需要为挂载点准备权限容器与授权规则。
- 需要把不同来源网段、读写模式、用户映射或优先级分开管理。

依赖关系：先有 `AccessGroup`，再在其下创建 `AccessRule`；`MountTarget` 通过 `AccessGroupName` 绑定权限组。同栈引用用 `Fn::GetAtt [<权限组逻辑ID>, AccessGroupName]`，既有权限组用无默认值的 String 参数经 `Ref` 传入。

## 权限组字段要点

以下属性均位于 `ALIYUN::NAS::AccessGroup` 的 `Properties` 下：

- `AccessGroupName`：必填 String，以大小写字母、数字或中横线开头，3~64 个字符；创建后不可更新。
- `AccessGroupType`：必填 String，枚举 `Vpc`、`Classic`；须与挂载点网络类型一致，VPC 内客户端选 `Vpc`，`Classic` 为存量场景；创建后不可更新。
- `Description`：可选 String，默认与名称相同；允许更新。
- `FileSystemType`：可选 String，枚举 `standard`（默认，通用型）、`extreme`（极速型）、`cpfs`（CPFS）；须与权限组要服务的文件系统类型一致；创建后不可更新。

可引用输出：`Fn::GetAtt` 仅支持 `AccessGroupName`。需求明确要求显式指定文件系统类型时，即使等于默认值也要写入 `Properties`。

## 权限规则字段要点

以下属性均位于 `ALIYUN::NAS::AccessRule` 的 `Properties` 下：

- `AccessGroupName`：必填 String，目标权限组名称；创建后不可更新。
- `SourceCidrIp`：可选 String，授权来源 IPv4 地址或 CIDR 网段；`Classic` 权限组只支持单一 IP 地址，不支持网段，VPC 权限组可用 CIDR；允许更新。放行 IPv4 客户端的场景应显式给出来源网段，并按实际客户端网段收敛。
- `Ipv6SourceCidrIp`：可选 String，源端 IPv6 CIDR 网段；仅中国内地各地域的极速型 NAS 支持，且文件系统须已开启 IPv6；只支持 VPC 网络，与 IPv4 来源互斥，不能同时填写；允许更新。
- `RWAccessType`：可选 String，枚举 `RDWR`（读写，默认）、`RDONLY`（只读）；允许更新。
- `UserAccessType`：可选 String，枚举 `no_squash`（默认，不映射）、`root_squash`（仅 root 映射为匿名用户）、`all_squash`（所有用户映射为匿名用户）；允许更新。
- `Priority`：可选 Integer，1~100，默认 1，1 为最高优先级；允许更新。
- `FileSystemType`：可选 String，枚举 `standard`（默认）、`extreme`；应与所属权限组的文件系统类型一致；允许更新。

可引用输出：`Fn::GetAtt` 仅支持 `AccessRuleId`。

## 局部示例

以下为最小局部片段，取值仅示意；需求未要求的可选项不主动补齐。

```yaml
Resources:
  <权限组逻辑ID>:
    Type: ALIYUN::NAS::AccessGroup
    Properties:
      AccessGroupName: {Ref: <权限组名参数>}
      AccessGroupType: Vpc
      FileSystemType: standard
  <权限规则逻辑ID>:
    Type: ALIYUN::NAS::AccessRule
    Properties:
      AccessGroupName:
        Fn::GetAtt: [<权限组逻辑ID>, AccessGroupName]
      SourceCidrIp: {Ref: <客户端网段参数>}
      RWAccessType: RDWR
      UserAccessType: no_squash
      Priority: 1
```

```yaml
Outputs:
  <权限组名输出名>:
    Value:
      Fn::GetAtt: [<权限组逻辑ID>, AccessGroupName]
  <权限规则ID输出名>:
    Value:
      Fn::GetAtt: [<权限规则逻辑ID>, AccessRuleId]
```

`FileSystemType`、`RWAccessType`、`UserAccessType` 与 `Priority` 为可选或带默认值的属性，仅在需求明确要求或需要偏离默认行为时写入。

## 易错边界

- 来源网段、读写模式、用户映射是三个独立控制项，互不替代；不要默认给所有地址授权，也不要把 `RDONLY` 与 `root_squash` 当成同一个开关。
- `Priority` 是 Integer，不是字符串；取值必须落在 1~100，数值越小优先级越高。
- 规则的 `FileSystemType` 枚举（`standard`/`extreme`）与权限组（含 `cpfs`）不同，勿把组枚举沿用到规则。
- 权限组类型须与挂载网络匹配；VPC 场景选 `Vpc` 权限组。
- IPv4 与 IPv6 来源互斥；IPv6 仅在官方限定的极速型、地域与 VPC 场景下可用。
- 权限规则生效不代表客户端网络可达；还需结合挂载点、网络路由与协议客户端确认。

## 官方来源

- `ALIYUN::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- `ALIYUN::NAS::AccessRule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule
- 权限规则优先级排序与经典网络来源限制（CreateAccessRule）：https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createaccessrule
