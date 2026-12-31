using System.Collections.Generic;
using System.IO;
using System.Linq;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Util;

namespace DirtBike
{
    /// <summary>Single player, on entering the world: this mod's old version (another mod id, so the new zip did not replace it)
    /// is installed as well. Says which file has to go. On a server everybody gets a chat line instead (DirtBikeModSystem).</summary>
    public class OldModDialog : GuiDialog
    {
        const double Width = 520;
        readonly List<Mod> old;

        public OldModDialog(ICoreClientAPI capi, IEnumerable<Mod> old) : base(capi) { this.old = old.ToList(); }

        public override string ToggleKeyCombinationCode => null;

        public override void OnGuiOpened()
        {
            Compose();
            base.OnGuiOpened();
        }

        void Compose()
        {
            string text = Lang.Get("modernvehicles:old-mod-dialog", string.Join(", ", old.Select(m => m.FileName)));
            CairoFont font = CairoFont.WhiteSmallText();
            double height = new TextDrawUtil().GetMultilineTextHeight(font, text, GuiElement.scaled(Width)) / RuntimeEnv.GUIScale + 10;
            ElementBounds body = ElementBounds.Fixed(0, 30, Width, height);
            ElementBounds left = ElementBounds.Fixed(EnumDialogArea.LeftFixed, 0, 30 + height + 15, 0, 0).WithFixedPadding(10, 2);
            ElementBounds right = ElementBounds.Fixed(EnumDialogArea.RightFixed, 0, 30 + height + 15, 0, 0).WithFixedPadding(10, 2);
            ElementBounds bg = ElementBounds.Fill.WithFixedPadding(GuiStyle.ElementToDialogPadding);
            bg.BothSizing = ElementSizing.FitToChildren;
            bg.WithChildren(body, left, right);
            SingleComposer = capi.Gui.CreateCompo("modernvehicles-oldmod", ElementStdBounds.AutosizedMainDialog.WithAlignment(EnumDialogArea.CenterMiddle))
                .AddShadedDialogBG(bg)
                .AddDialogTitleBar(Lang.Get("modernvehicles:old-mod-title"), () => TryClose())
                .BeginChildElements(bg)
                .AddRichtext(text, font, body)
                .AddSmallButton(Lang.Get("Open Mods Folder"), OpenFolder, left)
                .AddSmallButton(Lang.Get("modernvehicles:old-mod-close"), TryClose, right)
                .EndChildElements()
                .Compose();
        }

        bool OpenFolder()
        {
            NetUtil.OpenUrlInBrowser(Path.GetDirectoryName(old[0].SourcePath) ?? GamePaths.DataPathMods);
            return true;
        }
    }
}
