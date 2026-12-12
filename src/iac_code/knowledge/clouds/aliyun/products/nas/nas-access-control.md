# 配置 NAS 客户端访问权限

本页覆盖 `ALIYUN::NAS::AccessGroup` 与 `ALIYUN::NAS::AccessRule` 的授权决策，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。挂载网络与入口见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 何时采用

- 已有挂载点要新增、收紧或区分客户端权限时，优先在挂载点当前绑定的权限组内调整 `AccessRule`，不必新建文件系统或挂载点。
- 需要一套独立授权策略（例如按业务隔离读写范围）时，新建 `AccessGroup` 并在其中声明规则，再由 `MountTarget` 绑定该组。
- 只改来源网段、读写或用户映射时，不需要换网络类型；换网络类型涉及挂载点重建，应回到文件系统与挂载点专题决策。

## 资源关系

- `AccessGroup` 是规则容器，返回 `AccessGroupName`；`AccessRule` 依赖 `Properties.AccessGroupName` 指向目标组，返回 `AccessRuleId`。
- 权限是否作用于客户端，取决于 `MountTarget` 的 `Properties.AccessGroupName` 是否绑定了该组。新建组与规则后未绑定挂载点，不会改变客户端访问。
- `AccessGroupType` 必须与挂载点 `NetworkType` 一致：VPC 挂载用 `Vpc` 权限组，经典网络为存量场景。权限组与规则的 `FileSystemType` 应与目标文件系统类型一致。

## 权限组条件

- `AccessGroupName` 必填：3~64 个字符，以英文字母开头，可含字母、数字、下划线和短划线，不得与默认权限组同名。名称来自参数时，由调用方输入满足约束。创建后不可更新。
- `AccessGroupType` 必填，取 `Vpc` 或 `Classic`，创建后不可更新。新建授权通常配合 `Vpc` 挂载点；`Classic` 用于存量经典网络挂载点。
- `Description` 可选，默认与名称相同，允许更新。
- `FileSystemType` 可选，取值为 `standard`（默认）与 `extreme`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup)）；创建后不可更新，应与要服务的文件系统类型一致。
- 可引用输出仅为 `AccessGroupName`。同栈的挂载点或规则用它引用组名；既有权限组经无默认值 String 参数传入，无需重复创建。

## 授权规则条件

- `AccessGroupName` 必填且创建后不可更新；`FileSystemType` 可选并允许更新，取值为 `standard`（默认）与 `extreme`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule)），应与所属权限组和目标文件系统保持一致。
- `SourceCidrIp` 授权 IPv4 来源，可为单一 IP 或 CIDR 网段；`Classic` 权限组只支持单一 IP，不支持网段，`Vpc` 权限组可使用 CIDR。放行 IPv4 客户端的场景应按实际客户端网段显式给出，避免过宽授权。
- `Ipv6SourceCidrIp` 仅适用于中国内地极速型 NAS 且文件系统已启用 IPv6 的 VPC 场景，支持 IPv6 CIDR 或地址范围；它与 IPv4 来源互斥，不能同时填写。
- `RWAccessType` 常见取值为 `RDWR`（读写，默认）与 `RDONLY`（只读）；`UserAccessType` 常见取值为 `no_squash`（默认，不映射）、`root_squash`（仅 root 映射为匿名用户）与 `all_squash`（所有用户映射为匿名用户）。二者分别控制读写与身份映射，不能互相替代。
- `Priority` 为 Integer，取值 1~100，默认 1，1 为最高优先级；同一授权对象匹配多条规则时，高优先级规则生效（[CreateAccessRule](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createaccessrule)）。
- 可引用输出仅为 `AccessRuleId`。完整字段与取值以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule)为准。

## 复用与同栈引用

- 同栈新建权限组后，`AccessRule` 与 `MountTarget` 都可用 `Fn::GetAtt` 取该组的 `AccessGroupName`。
- 权限组已存在时，用无默认值 String 参数传入组名；规则与挂载点直接引用该参数，不要为了添加规则而重建权限组。
- 既有权限组除名称外还需要核对类型、规则数量或挂载点使用数量时，再声明数据源查询；输入、刷新与输出引用见[查询既有 NAS 权限组信息](knowledge://clouds/aliyun/products/nas/nas-accessgroup-lookup.md)。
- 只新增规则且挂载点已绑定该组时，不需要触碰文件系统；若同时新建组，必须创建或更新挂载点完成绑定。

## 易错边界

- 规则引用权限组时误用不存在的返回属性；权限组仅支持 `AccessGroupName`。
- `Priority` 写成字符串或越界；经典网络权限组使用 CIDR；IPv6 条件不满足却写入；IPv4 与 IPv6 来源同时填写。
- 权限组或规则的 `FileSystemType` 与目标文件系统不一致；权限组类型与挂载点网络类型不一致。
- 把 `RDONLY` 与 `root_squash` 视为同一安全开关，导致读写或身份映射不符合预期。

## 官方依据

- [ALIYUN::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup)
- [ALIYUN::NAS::AccessRule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule)
- [CreateAccessRule 优先级与来源限制](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createaccessrule)
- [经典网络挂载点限制](https://help.aliyun.com/zh/nas/user-guide/usage-notes)
