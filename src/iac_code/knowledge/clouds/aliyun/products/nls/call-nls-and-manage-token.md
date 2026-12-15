# 调用 NLS 服务与管理访问令牌

产品入口：[智能语音交互 NLS](knowledge://clouds/aliyun/products/nls/nls.md)。

## 何时采用

- 项目已创建或已选定既有项目，应用准备调用语音识别、语音合成或语音分析时，先完成服务开通、AccessKey 权限和调用准备，见[智能语音交互快速入门](https://help.aliyun.com/zh/isi/getting-started/start-here/)。
- 调用时用 `AppKey` 标识项目，用访问令牌完成身份验证。`AppKey` 与 `ProjectId` 的获取和引用见[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)。

## 依赖与准备

- `AppKey` 用于标识项目，与 AccessKey ID、AccessKey Secret 不同；重新创建项目或更换 `AppKey` 不需要因此更换 AccessKey。见[创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)。
- 应用使用具备项目所属账号资源访问权限的 AccessKey 获取访问令牌。使用 RAM 用户 AccessKey 时，该用户应属于项目所在账号并具有相应 NLS 权限；项目与生成令牌的 AccessKey 不属于同一账号时会出现 AppKey 不存在类错误。见[获取访问令牌](https://help.aliyun.com/zh/isi/user-guide/obtain-an-access-token-1/)。
- Token 不提供长期有效期。通过 SDK 或 OpenAPI获取 Token 后，按响应中的 `ExpireTime` 管理刷新时间；`ExpireTime` 是秒级 Unix 时间戳，使用毫秒接口时先换算。控制台获取方式仅适合临时调试，正式环境应通过 SDK 或 OpenAPI获取。
- 到期前获取新 Token；重新获取不会使旧 Token 立即失效，旧 Token 在有效期内仍可使用。刷新策略按调用侧可用性与重叠期设计，不要写成必须先废弃旧 Token。
- ROS 模板只创建项目并输出 `AppKey` 或 `ProjectId`；AccessKey、AccessKey Secret、Token 和模型配置由应用侧或密钥管理体系管理，不写入模板、参数默认值、Outputs 或日志。

## 容易踩的坑

- 把 `AppKey` 当作鉴权凭据或长期令牌；它只标识项目，鉴权仍依赖 Token。
- Token 过期后继续复用，未按 `ExpireTime` 提前刷新，导致调用失败。
- 项目与生成 Token 的 AccessKey 不属于同一账号，或 RAM 用户缺少 NLS 权限。
- 把 AccessKey、AccessKey Secret 或 Token 写入模板、Outputs、参数默认值或日志，造成凭据泄露。
- 以为 ROS 创建项目即完成服务开通、权限授权或运行时鉴权；这些仍需应用侧准备。

## 官方资料

- [智能语音交互快速入门](https://help.aliyun.com/zh/isi/getting-started/start-here/)
- [获取访问令牌](https://help.aliyun.com/zh/isi/user-guide/obtain-an-access-token-1/)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
- [智能语音交互产品常见问题](https://help.aliyun.com/zh/isi/support/common-faq-about-services/)
