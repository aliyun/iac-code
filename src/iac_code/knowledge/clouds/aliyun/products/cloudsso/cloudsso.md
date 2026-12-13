# 云SSO（CloudSSO）

云SSO基于阿里云资源目录RD（Resource Directory）提供多账号统一身份管理与访问控制：统一管理企业中使用阿里云的用户，一次性配置企业身份管理系统与阿里云的SAML单点登录，并统一配置所有用户对RD账号的访问权限（[什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)、[云SSO文档](https://help.aliyun.com/zh/cloudsso/)）。

用ROS管理云SSO时，先分清本次要改变的是身份组织（目录、用户、用户组、成员关系）还是账号访问（访问授权、RAM用户同步）：前者决定「谁属于哪个用户组」，后者决定「哪个主体能访问哪个RD账号」。把用户加入用户组本身不授予任何账号访问权限。以下指引面向ROS原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中的云SSO资源。

## 资源选型与专题

- 创建目录、用户组、用户（`ALIYUN::CloudSSO::Directory`、`ALIYUN::CloudSSO::Group`、`ALIYUN::CloudSSO::User`）：命名与唯一性约束、复用既有身份与同栈创建、条件创建 → [目录、用户与用户组管理](knowledge://clouds/aliyun/products/cloudsso/directory-user-group.md)。
- 把已有用户加入已有用户组（`ALIYUN::CloudSSO::UserToGroupAddition`）：成员关系的依赖、最小变更接线、条件分支 → [把用户加入用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-membership.md)。
- 为用户/用户组授予RD账号访问权限（`ALIYUN::CloudSSO::AccessAssignment`）→ [配置跨账号访问授权](knowledge://clouds/aliyun/products/cloudsso/accessassignment.md)。
- 把用户/用户组同步（预置）为RD账号中的RAM用户（`ALIYUN::CloudSSO::UserProvision`）→ [把身份同步为RAM用户](knowledge://clouds/aliyun/products/cloudsso/userprovision.md)。
- 仅处理现有目录中的单项操作时，见[创建和复用用户组](knowledge://clouds/aliyun/products/cloudsso/group-management.md)、[开通与维护用户](knowledge://clouds/aliyun/products/cloudsso/user-management.md)和[规划目录、身份来源与条件部署](knowledge://clouds/aliyun/products/cloudsso/plan-directory-and-conditional-deployment.md)。
- 通用ROS规则（条件部署、内置函数、参数元数据）：共享Wiki [ROS模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)、[产品导航](knowledge://clouds/aliyun/products/index.md)。

## 资源关系与依赖

- 目录是身份容器：`Directory` 创建目录，其余资源都不创建目录，`DirectoryId` 必填且指向已存在的云SSO目录；同一目录内管理时，各资源的 `DirectoryId` 必须一致。
- 身份与关系分离：`Group` 与 `User` 只创建身份，两者都没有成员属性；「用户属于组」必须由 `UserToGroupAddition` 显式声明，它只引用目录、用户组、用户三个既有标识，不创建任何身份。
- 三类「关系」操作互不替代：`UserToGroupAddition` 管目录内成员关系；`AccessAssignment` 管到目标账号的访问授权，须引用一个访问配置；`UserProvision` 管RAM用户同步，须指定删除与同名冲突处理策略。字段约束各自独立，不得互相套用，也不要把某一场景的选择推广为产品全局限制；三者都不创建目录、身份、访问配置或目标账号。
- 标识来源两种：对象已存在时由调用方经String参数用 `Ref` 提供ID；随模板创建时用 `Fn::GetAtt` 引用已声明资源的输出，ROS据属性引用自动建立创建顺序依赖。各资源已核实的输出属性与未核实项见对应专题，不要凭字段名或API/SDK参数推断ROS层级。

## 关键操作决策

- 复用还是同栈创建：身份已预先创建或由其他栈管理时传入既有ID，不要为了接线引用而重复创建已有身份；需要随模板一起创建身份时才同栈声明 Directory/Group/User。
- 按组治理还是按用户治理：以用户组为主体做访问授权或用户预置时，成员构成由 `UserToGroupAddition` 维护，增减成员通过新增/删除成员关系资源表达（其三个ID属性不允许更新），不必改动授权或预置配置。
- 最小变更补成员关系：在已定义目录、用户与用户组的既有模板上只新增一条 `UserToGroupAddition`，三个属性复用与既有定义一致的标识来源（同一参数 `Ref` 或同一 `Fn::GetAtt` 目标）；既有资源、参数、条件与输出保持原值，详见[把用户加入用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-membership.md)。
- 条件部署依赖链：被引用的 Directory/Group/User 挂 `Condition` 时，引用其属性的下游资源与输出必须挂同一（或等价成立）条件；条件不成立的分支只能改用既有ID参数。条件只决定是否创建，不放宽必填与取值约束。
- 命名约束互不相同：`DirectoryName` 全局唯一，`UserName` 目录内唯一且创建后不可改，`GroupName` 与 `UserName` 的字符集和长度上限不同，正则不得混用，详见[目录、用户与用户组管理](knowledge://clouds/aliyun/products/cloudsso/directory-user-group.md)。
- 配置显式性：只写必填、条件必填与用户要求的属性，不主动补齐可选默认值；用户明确指定的取值即使等于服务默认值也显式写入。
- 参数元数据 `AssociationProperty`/`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数定义内，不属于资源 `Properties`，用法见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 声明资源仅表示创建配置，不代表云端成员关系、同步、授权或登录已生效；云端执行结果不能从模板推断。

## 字段与约束的查询入口

- 本目录各页只保留会改变设计、配置或排查结论的字段与条件；完整属性、输出与其他部署模式的条件必选项以各专题给出的官方资源定义页为准，也可用ROS `GetResourceType` 读取线上资源schema。
- 文档中被截断或未列出的细节（命名规则的其余禁止项、各类ID格式、策略取值语义、未列出的属性与输出）先核对线上schema再使用，不要凭记忆补写，也不要把摘录中的部分取值当作完整枚举。
