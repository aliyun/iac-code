# ACR 命名空间与镜像仓库规划

## 何时采用
- 统一命名与默认策略：在企业实例下先创建命名空间，再创建镜像仓库；命名空间适合作为团队、项目或环境的隔离边界。
- 自动建仓：命名空间 `Properties.AutoCreate` 设为 `true` 时，推送镜像到不存在的仓库可自动创建仓库；设为 `false` 时需要显式创建仓库，适合要求逐仓预设配置的场景。
- 精确治理单个仓库：显式创建 `ALIYUN::CR::Repository`，逐仓控制可见性、摘要与标签不可变性，适合核心仓库或需要统一审计的场景。

## 命名空间
- `Properties.InstanceId`：所属企业实例 ID；当前官方 schema 将其标为可选，企业版编排中按实例归属填写。
- `Properties.Namespace`：必填名称，长度 2～30 位，可包含小写字母、数字、短划线（`-`）、下划线（`_`），不能以短划线或下划线开头。
- `Properties.AutoCreate`：布尔，控制是否自动创建镜像仓库。
- `Properties.DefaultVisibility`：取值 `PUBLIC` 或 `PRIVATE`，控制自动创建的仓库的默认可见性；显式指定命名空间默认可见性时，把所选枚举写入该属性。
- 可返回 `Namespace`（名称）、`NamespaceId`（身份值）与 `InstanceId`；名称与身份值的引用规则见 [ACR 资源引用与输出选择](knowledge://clouds/aliyun/products/cr/references.md)。
- OpenAPI 差异：`CreateNamespace` 使用 `AutoCreateRepo` 和已弃用的 `DefaultRepoType`；ROS 模板对应使用 `AutoCreate` 与 `DefaultVisibility`，不要把 API/SDK 参数名照搬进 ROS 属性。见 [ALIYUN::CR::Namespace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace) 与 [CreateNamespace](https://help.aliyun.com/zh/acr/developer-reference/api-cr-2018-12-01-createnamespace)。

## 镜像仓库
- `Properties.InstanceId`：所属企业实例 ID；当前官方 schema 将其标为可选，企业版编排中按实例归属填写。
- `Properties.RepoNamespace`：必填，仓库所属命名空间的名称，不是 `NamespaceId`。复用已有命名空间时直接填名称；同栈新建命名空间时读取其 `Namespace` 返回值。
- `Properties.RepoName`：必填，长度 2～64 位，可包含小写字母、数字、半角句点（`.`）、短划线（`-`）、下划线（`_`）。
- `Properties.RepoType`：必填，控制显式创建的单个仓库的可见性；常见示例为 `PRIVATE`、`PUBLIC`，完整取值以 [ALIYUN::CR::Repository](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository) 为准。显式创建仓库时不要依赖命名空间默认可见性。
- `Properties.Summary`：必填，长度 1～100 位，用于描述仓库用途。
- `Properties.TagImmutability`：可选布尔，`true` 表示标签不可变；仅在需要防止镜像标签被覆盖时开启。
- 可返回 `RepoId`、`RepoName`、`RepoType`、`RepoNamespace` 与 `InstanceId`。

## 易错边界
- `DefaultVisibility` 只作用于自动创建的仓库，不能替代显式仓库的 `RepoType`。
- `RepoNamespace` 与 `Namespace` 返回值都是名称；`NamespaceId` 是另一身份值，误填会造成引用语义错误。
- 自动建仓只解决“推送时仓库不存在”的场景，不代替仓库摘要、可见性、RAM 授权或网络规划。
- RAM 授权、仓库可见性与 VPC 内网访问相互独立；公开或私有仓库不会自动改变网络绑定或账号权限。
