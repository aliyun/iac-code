# 管理命名空间与镜像仓库

返回[容器镜像服务 ACR 企业版主入口](knowledge://clouds/aliyun/products/cr/cr.md)。

## 何时采用

- 创建命名空间：需要按团队、项目或环境隔离制品归属时创建 `ALIYUN::CR::Namespace`；命名空间是仓库边界，具体镜像或 Chart 仓库由 `ALIYUN::CR::Repository` 表示（[Namespace schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace)）。
- 复用已有命名空间：仓库的 `Properties.RepoNamespace` 直接使用该命名空间名称；不要因为创建仓库而重复创建命名空间资源。
- 随栈新建命名空间：使用 `ALIYUN::CR::Namespace`；同栈仓库需要名称时，用 `Fn::GetAtt` 取该资源的 `Namespace` 返回值。
- 允许自动建仓：命名空间设置 `Properties.AutoCreate=true`，并用 `Properties.DefaultVisibility` 约束自动创建仓库的默认可见性，适合希望推送即建仓、且对单个仓库属性无差异要求的场景。
- 显式管理单个仓库：使用 `ALIYUN::CR::Repository`，适合需要固定仓库名称、摘要、可见性或标签不可变性的场景；关闭自动建仓后需要仓库时应显式声明。

## 依赖与引用

- 命名空间与仓库都依赖企业实例：`Properties.InstanceId` 必须指向同一实例，并与复用实例的输入或新建实例的输出一致；已有实例用 `Ref` 引用参数，同栈实例用 `Fn::GetAtt` 取 `InstanceId`。
- 仓库依赖命名空间名称：`Properties.RepoNamespace` 填名称，不是 `NamespaceId`；引用同栈新建命名空间时取其 `Namespace` 返回值，复用已有命名空间时直接填名称。
- 命名空间名称是业务归属标识，`NamespaceId` 是另一个身份值；需要身份输出时才使用 `NamespaceId`。
- 可引用输出：命名空间常用 `Namespace`（名称）与 `NamespaceId`（身份值）；仓库常用 `RepoId`。按下游需要选择名称或身份值，不要混用；完整返回清单以官方 schema 为准。

## 关键字段与适用条件

### `ALIYUN::CR::Namespace`

字段定义见[官方 Namespace schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace)。

- `Properties.Namespace`：命名空间名称；完整命名规则与校验以[官方 Namespace schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace) 为准。输入属性与 `Fn::GetAtt` 返回值同名，均为名称。
- `Properties.AutoCreate`：布尔，控制是否自动创建镜像仓库；需要手工管理仓库时显式设为 `false`。
- `Properties.DefaultVisibility`：自动创建仓库的默认可见性，取值为 `PUBLIC` 或 `PRIVATE`；显式指定命名空间默认可见性时，把所选枚举写入该属性。该属性只作用于自动创建的仓库。
- `Properties.InstanceId`：所属企业实例 ID。
- 可引用输出：`Namespace`（名称，供 `RepoNamespace` 引用）、`NamespaceId`（身份值）与 `InstanceId`；完整返回清单以官方 schema 为准。

与 OpenAPI 的字段差异：`CreateNamespace` OpenAPI 使用 `AutoCreateRepo` 和已弃用的 `DefaultRepoType`；ROS 模板使用对应的 `AutoCreate` 与 `DefaultVisibility`。不要把 API/SDK 参数名照搬进 ROS `Properties`，也不要用弃用字段替代 ROS 字段（[CreateNamespace OpenAPI](https://help.aliyun.com/zh/acr/developer-reference/api-cr-2018-12-01-createnamespace)）。

### `ALIYUN::CR::Repository`

字段定义见[官方 Repository schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository)。

- `Properties.InstanceId`：所属企业实例 ID，须与命名空间所属实例一致。
- `Properties.RepoNamespace`：仓库所属命名空间名称；不是 `NamespaceId`。引用同栈新建命名空间时取其名称返回值，最短局部片段（逻辑 ID 按实际模板指定）：

```json
"RepoNamespace": {"Fn::GetAtt": ["<命名空间资源逻辑ID>", "Namespace"]}
```

- `Properties.RepoName`：仓库名称；完整命名规则与校验以[官方 Repository schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository) 为准。
- `Properties.RepoType`：显式创建单个仓库时的可见性，常见取值为 `PRIVATE` 或 `PUBLIC`；显式创建仓库时用该属性控制可见性，而不是命名空间的 `DefaultVisibility`。
- `Properties.Summary`：必填仓库摘要，不能因其他字段齐全而省略；长度等完整校验以[官方 Repository schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository) 为准。
- `Properties.TagImmutability`：可选布尔，标签不可变性；仅在需要固定镜像标签时显式启用。
- 可引用输出：`RepoId`（仓库身份值）；完整返回清单以官方 schema 为准。

## 易错边界

- 可见性控制分两层：命名空间 `DefaultVisibility` 只作用于自动创建的仓库；显式创建单个仓库时由 `Repository.RepoType` 决定，两者不能互相替代。
- 自动建仓与显式建仓是两个控制点：`AutoCreate=false` 时推送镜像不会自动建仓，需要仓库就显式声明 `Repository`；显式仓库的可见性不要再依赖命名空间默认值。
- `RepoNamespace` 误填 `NamespaceId` 会造成引用语义错误；需要输出身份值时才使用 `NamespaceId`。
- `Summary` 是必填属性，遗漏会导致配置不完整。
- 仓库读写权限（RAM）、镜像可见性与网络可达性相互独立：私有仓库不自动绑定 VPC，VPC 绑定不授予读写权限，也不等于公开仓库；网络判断见[开通 VPC 内网访问](knowledge://clouds/aliyun/products/cr/vpc-access.md)。
- ROS 属性拼写不等于 OpenAPI/SDK 参数拼写：`NamespaceName` 不是 ROS 命名空间输入属性键，命名空间输入属性是 `Namespace`，仓库命名空间输入属性是 `RepoNamespace`。

## 官方来源

- `ALIYUN::CR::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace
- `ALIYUN::CR::Repository`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository
- `CreateNamespace` OpenAPI：https://help.aliyun.com/zh/acr/developer-reference/api-cr-2018-12-01-createnamespace
